# Accord-managed external requests

The four public operating-mode IPC entry points forward on/off requests to Accord.ExternalAutomation.v1 when that controller is present. They do not directly change DataCenter state or install third-party targeting/settings overrides in this case. Accord accepts requests only through its currently selected engine; no external request chooses an engine.

Off and TargetOnly request automatic execution off; the other valid modes request it on. All four entry points use the same RSR IPC source name because the existing endpoints carry no caller identity. In particular AutoDuty starts through AutodutyChangeOperatingModeWithOverrides but stops through ChangeOperatingModeWithOverrides: these must form one on/off stream. BOCCHI Henched/Off also uses this stream.

Accord's private ownership handler continues using UpdateState directly and therefore does not recurse through the public adapters. Absent Accord, public entry points retain the upstream paths; controller errors do not fall through into independent execution. Existing persistent ownership recovery after unloading Accord is unchanged.

No caller stack walks, polling, UI changes, rotation changes or saved engine settings are added. The transport matches Wrath's adapter. tests/test_external_automation.py executes the production IPC method bodies with a fake controller and verifies both interception and standalone fallback. Native BOCCHI/AutoDuty acceptance requires the matching client/engine versions.
