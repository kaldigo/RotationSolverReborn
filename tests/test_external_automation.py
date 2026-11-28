from pathlib import Path
import subprocess, tempfile, unittest

ROOT=Path(__file__).resolve().parents[1]

def method(source, signature):
    start=source.index(signature); end=source.index('{',start)+1; depth=1
    while depth:
        depth+=(source[end]=='{')-(source[end]=='}');end+=1
    return source[start:end]

class ExternalAutomationTests(unittest.TestCase):
    def test_production_ipc_entry_points_and_standalone_fallback(self):
        source=(ROOT/'RotationSolver/IPC/IPCProvider.cs').read_text(encoding='utf-8-sig')
        signatures=['public void ChangeOperatingMode(', 'public void ChangeOperatingModeWithOverrides(',
                    'public void AutodutyChangeOperatingMode(', 'public void AutodutyChangeOperatingModeWithOverrides(',
                    'private static bool RouteAutomation(']
        methods='\n'.join(method(source,s) for s in signatures)
        harness=r'''
using System;
using Newtonsoft.Json.Linq;
class Program {
 static void Check(bool ok,string why) {if(!ok)throw new Exception(why);}
 static void Main() {
  var ipc=new RotationSolver.IPC.IPCProvider(); bool enabled=false; string source="";int routed=0;
  ECommons.DalamudServices.Svc.Bus.Handler=json=>{
   var m=JObject.Parse(json);source=m.Value<string>("Source")!;enabled=m.Value<bool>("Enabled");routed++;
   return new JObject{["Version"]=1,["Success"]=true,["Accepted"]=true}.ToString();
  };
  ipc.ChangeOperatingMode(StateCommandType.Henched);Check(enabled&&routed==1&&RSCommands.Native==0,"BOCCHI Henched bypassed Accord");
  string bocchi=source;
  ipc.AutodutyChangeOperatingModeWithOverrides(StateCommandType.AutoDuty,default,default,default,default,default);
  Check(enabled&&routed==2&&RSCommands.Native==0,"AutoDuty override bypassed Accord");string dutyOn=source;
  ipc.ChangeOperatingModeWithOverrides(StateCommandType.Off,default,default,default,default);
  Check(!enabled&&routed==3&&RSCommands.Native==0&&source==dutyOn,"AutoDuty start/stop used inconsistent request channels");
  ipc.AutodutyChangeOperatingMode(StateCommandType.AutoDuty,default);Check(enabled&&routed==4&&source==bocchi,"Autoduty IPC not routed");
  ipc.ChangeOperatingMode(StateCommandType.TargetOnly);Check(!enabled&&routed==5,"Target-only enabled automatic execution");
  ipc.ChangeOperatingMode((StateCommandType)255);Check(routed==5&&RSCommands.Native==0,"Unknown mode changed execution");
  ECommons.DalamudServices.Svc.Bus.Handler=_=>throw new Exception("controller gone");
  ipc.ChangeOperatingMode(StateCommandType.Auto);Check(RSCommands.Native==0,"Failed controller call fell through into native execution");
  ECommons.DalamudServices.Svc.Bus.Handler=null;
  ipc.ChangeOperatingMode(StateCommandType.Auto);ipc.AutodutyChangeOperatingModeWithOverrides(StateCommandType.Off,default,default,default,default,default);
  Check(RSCommands.Native==2,"Standalone RSR modes no longer execute");
  Console.WriteLine("Actual RSR operating-mode IPC methods: BOCCHI, both AutoDuty variants, common on/off channel, target-only, errors and standalone passed.");
 }
}
enum StateCommandType:byte {Off,Auto,TargetOnly,Manual,AutoDuty,Henched,PvP}
enum TargetHostileType {All} enum TargetingType {Default} enum SettingOverride {Default}
static class DataCenter { public static bool IsPvP; public static int Role; }
static class PluginLog { public static void Debug(string s) {} }
static class RSCommands {
 public static int Native;
 public static void UpdateState(StateCommandType s,int r,object? o=null)=>Native++;
 public static void AutodutyUpdateState(StateCommandType s,int r,TargetingType t,object? o=null)=>Native++;
}
namespace RotationSolver.IPC {
 class IPCProvider {
  static object CreateOverrides(TargetHostileType a,SettingOverride b,SettingOverride c,SettingOverride d)=>new();
  __METHODS__
 }
}
namespace Dalamud.Plugin.Ipc { public interface ICallGateSubscriber<T,R> {bool HasFunction{get;} R InvokeFunc(T input);} }
namespace ECommons.DalamudServices {
 static class Svc { public static PI PluginInterface=new();public static Bus Bus=new(); }
 class PI {public Dalamud.Plugin.Ipc.ICallGateSubscriber<string,string> GetIpcSubscriber<T,R>(string s)=>Svc.Bus;}
 class Bus: Dalamud.Plugin.Ipc.ICallGateSubscriber<string,string> {
  public Func<string,string>? Handler;public bool HasFunction=>Handler!=null;public string InvokeFunc(string s)=>Handler!(s);
 }
}
namespace AccordDiagnostics {static class DiagnosticLog { public static void Event(string k,Func<object> d,string? key=null){} }}
'''.replace('__METHODS__',methods)
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            (p/'Program.cs').write_text(harness)
            adapter=ROOT/'RotationSolver/IPC/AccordAutomationRequests.cs'
            (p/'Test.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType><Nullable>enable</Nullable></PropertyGroup><ItemGroup><Compile Include="'+str(adapter)+'"/><PackageReference Include="Newtonsoft.Json" Version="13.0.3"/></ItemGroup></Project>')
            result=subprocess.run(['dotnet','run','--project',str(p/'Test.csproj'),'-c','Release','-p:UseSharedCompilation=false'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)

if __name__=='__main__':unittest.main()
