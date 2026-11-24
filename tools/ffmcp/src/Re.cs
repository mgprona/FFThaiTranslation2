using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using UnityEngine;

namespace FFMcp
{
    /// <summary>Version-tolerant reflection helpers. Every lookup returns null instead of throwing.</summary>
    internal static class Re
    {
        private static Type[] _types;
        private static readonly Dictionary<string, Type> TypeCache = new Dictionary<string, Type>();
        private static readonly Dictionary<string, object> SingletonCache = new Dictionary<string, object>();

        public static void Invalidate()
        {
            _types = null;
            TypeCache.Clear();
            SingletonCache.Clear();
        }

        private static Type[] AllTypes()
        {
            if (_types != null) return _types;
            var list = new List<Type>();
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                try { list.AddRange(asm.GetTypes()); } catch { /* dynamic/partial assemblies */ }
            }
            _types = list.ToArray();
            return _types;
        }

        /// <summary>Exact full name first, then simple name (game types live in the global namespace).</summary>
        public static Type Type(string name)
        {
            if (string.IsNullOrEmpty(name)) return null;
            if (TypeCache.TryGetValue(name, out var cached)) return cached;

            var all = AllTypes();
            var t = all.FirstOrDefault(x => x.FullName == name) ?? all.FirstOrDefault(x => x.Name == name);
            TypeCache[name] = t;
            return t;
        }

        /// <summary>Live instance: static singleton-style member first (this may lazily create it), then scene lookup.</summary>
        public static object Singleton(string name)
        {
            var t = Type(name);
            if (t == null) return null;

            if (SingletonCache.TryGetValue(name, out var hit))
            {
                if (!(hit is UnityEngine.Object uo) || uo != null) return hit;
                SingletonCache.Remove(name);
            }

            object resolved = null;
            foreach (var prop in new[] { "singleton", "Singleton", "instance", "Instance" })
            {
                try
                {
                    var p = t.GetProperty(prop, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                    if (p != null)
                    {
                        var v = p.GetValue(null, null);
                        if (v != null) { resolved = v; break; }
                    }
                    var f = t.GetField(prop, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                    if (f != null)
                    {
                        var v = f.GetValue(null);
                        if (v != null) { resolved = v; break; }
                    }
                }
                catch { /* try the next name */ }
            }

            if (resolved == null)
            {
                try
                {
                    if (typeof(ScriptableObject).IsAssignableFrom(t))
                        resolved = ScriptableObject.FindObjectOfType(t);
                    else
                    {
                        resolved = UnityEngine.Object.FindObjectOfType(t);
                        if (resolved == null)
                        {
                            // Inactive scene objects (and components on disabled objects) are invisible to FindObjectOfType.
                            foreach (var o in Resources.FindObjectsOfTypeAll(t))
                            {
                                if (o is Component c && c.gameObject.scene.IsValid()) { resolved = c; break; }
                            }
                        }
                    }
                }
                catch { resolved = null; }
            }

            if (resolved != null) SingletonCache[name] = resolved;
            return resolved;
        }

        /// <summary>Read a property or field by name, walking up the type hierarchy. Never throws.</summary>
        public static object Get(object target, string member)
        {
            if (target == null || string.IsNullOrEmpty(member)) return null;
            var t = target.GetType();
            while (t != null)
            {
                try
                {
                    var p = t.GetProperty(member, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                    if (p != null && p.GetIndexParameters().Length == 0) return p.GetValue(target, null);

                    var f = t.GetField(member, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                    if (f != null) return f.GetValue(target);
                }
                catch { /* keep walking */ }
                t = t.BaseType;
            }
            return null;
        }

        public static string Str(object value)
        {
            if (value == null) return string.Empty;
            if (value is float f) return f.ToString("0.###");
            if (value is double d) return d.ToString("0.###");
            return value.ToString();
        }

        public static long Long(object value)
        {
            try
            {
                if (value == null) return 0;
                if (value is bool b) return b ? 1 : 0;
                return Convert.ToInt64(value);
            }
            catch { return 0; }
        }

        /// <summary>Dump instance fields (public + private) of an object, capped.</summary>
        public static string Dump(object target, int max = 80)
        {
            if (target == null) return string.Empty;
            var sb = new System.Text.StringBuilder();
            int n = 0;
            var t = target.GetType();
            foreach (var f in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
            {
                if (n++ >= max) { sb.Append("..."); break; }
                string v;
                try { v = Str(f.GetValue(target)); } catch { v = "<error>"; }
                if (v.Length > 120) v = v.Substring(0, 120) + "…";
                sb.Append(f.Name).Append('=').Append(v).Append(';');
            }
            return sb.ToString();
        }
    }
}
