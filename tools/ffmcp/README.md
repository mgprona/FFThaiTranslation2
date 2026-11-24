# FFmcp — In-Game LQA Test Harness

Dev-only loopback TCP bridge (`FFMcpBridge_FF.dll`) for observing and screenshotting a running Farthest Frontier session without input injection.

1. Build & stage into `Mods\` (dev testing only): `dotnet build tools\ffmcp\src\FFMcp_FF.csproj -c Debug -p:StageToMods=true`
2. Launch game via **Steam Play**, then run: `python -X utf8 tools\ffmcp\tools\lqa_runner.py`
3. Remove `FFMcpBridge_FF.dll` from `Mods\` before subscriber-realistic release testing.
