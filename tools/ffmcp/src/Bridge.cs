using System;
using System.Collections.Concurrent;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using MelonLoader;

namespace FFMcp
{
    /// <summary>
    /// Loopback line protocol: "TOKEN|VERB|ARG\n" in, one JSON line out.
    /// Socket thread only parses and enqueues; every game call runs on the Unity main thread via <see cref="Pump"/>.
    /// </summary>
    internal static class Bridge
    {
        public sealed class Job
        {
            public string Verb;
            public string Arg;
            public string Reply;
            public readonly ManualResetEventSlim Done = new ManualResetEventSlim(false);
        }

        private static readonly ConcurrentQueue<Job> Queue = new ConcurrentQueue<Job>();
        private static TcpListener _listener;
        private static Thread _thread;
        private static volatile bool _running;

        public static string Token { get; private set; } = string.Empty;
        public static int Port { get; private set; }
        public static int Handled;
        public static string LastError = string.Empty;

        public static void Start(int port, string token)
        {
            Port = port;
            Token = token;
            try
            {
                _listener = new TcpListener(IPAddress.Loopback, port);
                _listener.Start();
                _running = true;
                _thread = new Thread(AcceptLoop) { IsBackground = true, Name = "FFMcpBridge" };
                _thread.Start();
                MelonLogger.Msg($"[FFMcp] bridge listening on 127.0.0.1:{port}");
            }
            catch (Exception e)
            {
                LastError = e.Message;
                MelonLogger.Error($"[FFMcp] bridge failed to start: {e.Message}");
            }
        }

        public static void Stop()
        {
            _running = false;
            try { _listener?.Stop(); } catch { }
            try { _listener = null; } catch { }
        }

        private static void AcceptLoop()
        {
            while (_running)
            {
                TcpClient client;
                try { client = _listener.AcceptTcpClient(); }
                catch { break; }

                try { HandleClient(client); }
                catch (Exception e) { LastError = e.Message; }
                finally { try { client.Close(); } catch { } }
            }
        }

        private static void HandleClient(TcpClient client)
        {
            client.NoDelay = true;
            using var stream = client.GetStream();
            using var reader = new StreamReader(stream, Encoding.UTF8);
            using var writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true };

            string line = reader.ReadLine();
            if (line == null) return;

            string reply;
            var parts = line.Split(new[] { '|' }, 3);
            if (parts.Length < 2 || parts[0] != Token)
            {
                reply = Json.Err("bad token");
            }
            else
            {
                var job = new Job { Verb = parts[1].Trim(), Arg = parts.Length > 2 ? parts[2] : string.Empty };
                Queue.Enqueue(job);
                if (!job.Done.Wait(TimeSpan.FromSeconds(15)))
                    reply = Json.Err("timeout: main thread did not answer (is a map loaded?)");
                else
                    reply = job.Reply ?? Json.Err("no reply");
            }

            writer.WriteLine(reply);
            Handled++;
        }

        /// <summary>Drains the queue on the Unity main thread. Call from OnUpdate.</summary>
        public static void Pump()
        {
            while (Queue.TryDequeue(out var job))
            {
                try { job.Reply = Verbs.Execute(job.Verb, job.Arg); }
                catch (Exception e) { job.Reply = Json.Err(e.GetType().Name + ": " + e.Message); }
                finally { job.Done.Set(); }
            }
        }
    }
}
