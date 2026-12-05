using System;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.IO;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Simulate only the three native Unity input calls. Execute the same keyboard
// enumeration and gate instructions that will be installed in the game.
public class VerifyOpening {
    public static bool modern;
    public static bool New(){return modern;}
    public static int pressed;
    public static bool focused, hasInput, throws;
    public static bool Focused(){return focused;}
    public static bool Any(){if(throws)throw new InvalidOperationException();return hasInput;}
    public static bool Down(int key){return key==pressed;}
    static void Assert(bool ok,string why){if(!ok)throw new Exception(why);}
    static void Main(string[] args){
        int tests=0;
        foreach(var file in args){
            using(var m=ModuleDefinition.ReadModule(file)){
                var gate=m.GetType("SeaPower.UnitUnlock.OpeningKeyGate");
                var s=m.GetTypes().Single(t=>t.FullName=="SeaPower.UnitUnlock.CampaignOpening/Session");
                var frame=s.Methods.Single(x=>x.Name=="Frame");
                var names=frame.Body.Instructions.Where(i=>i.Operand is MethodReference).Select(i=>((MethodReference)i.Operand).Name).ToList();
                Assert(names.Contains("CanSkipAt") && names.Contains("FreshKeyboardPress") && names.Contains("get_Position"),"opening integration");
                Assert(s.Methods.Single(x=>x.Name=="Opened").Body.Instructions.Any(i=>object.Equals(i.Operand,"아무 키나 누르면 건너뜁니다")),"hint");
                var fresh=s.Methods.Single(x=>x.Name=="FreshKeyboardPress");
                s.Methods.Remove(fresh);gate.Methods.Add(fresh);
                var disabled=s.Fields.Single(f=>f.Name=="openingLegacyInputUnavailable");
                s.Fields.Remove(disabled);gate.Fields.Add(disabled);
                var map=new Dictionary<string,string>{{"get_isFocused","Focused"},{"get_anyKeyDown","Any"},{"GetKeyDown","Down"},{"Pressed","New"}};
                foreach(var i in fresh.Body.Instructions.Where(i=>i.OpCode==OpCodes.Call)) {
                    var orig=(MethodReference)i.Operand;
                    i.Operand=m.ImportReference(typeof(VerifyOpening).GetMethod(map[orig.Name]));
                }
                // Test the gate in isolation from native game constructors.
                foreach(var t in m.Types.ToArray()) if(t!=gate && t.Name!="<Module>")m.Types.Remove(t);
                m.Assembly.CustomAttributes.Clear();m.CustomAttributes.Clear();m.Resources.Clear();
                m.Assembly.Name.Name="GateTest"+Guid.NewGuid().ToString("N");
                using(var buf=new MemoryStream()){
                    m.Write(buf);
                    var compiled=Assembly.Load(buf.ToArray()).GetType(gate.FullName);
                    var flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
                    var physical=compiled.GetMethod("FreshKeyboardPress",flags);
                    var press=compiled.GetMethod("Press",flags);
                    var play=compiled.GetMethod("Playing",flags);
                    var release=compiled.GetMethod("Release",flags);
                    foreach(var key in new[]{97,122,49,32,13,27,282,306,303,256,275}){
                        pressed=key;hasInput=focused=true;throws=modern=false;
                        Assert((bool)physical.Invoke(null,null),"key "+key);
                        var g=Activator.CreateInstance(compiled,true);
                        play.Invoke(g,new object[]{1.0});
                        Func<int,bool,double,int> send=(k,r,t)=>Convert.ToInt32(press.Invoke(g,new object[]{k,r,t}));
                        Assert(send(key,false,1.1)==0,"launch grace");
                        Assert(send(key,true,2.0)==0 && send(key,false,2.0)==0,"held");
                        release.Invoke(g,new object[]{key});
                        Assert(send(key,false,2.0)==2 && send(key+1,false,2.1)==0,"one skip");
                        tests+=4;
                    }
                    foreach(var key in new[]{0,323,324,330,350}){
                        pressed=key;Assert(!(bool)physical.Invoke(null,null),"non-key "+key);tests++;
                    }
                    pressed=97;focused=false;Assert(!(bool)physical.Invoke(null,null),"focus");
                    focused=true;hasInput=false;Assert(!(bool)physical.Invoke(null,null),"no input");
                    hasInput=true;throws=true;Assert(!(bool)physical.Invoke(null,null),"legacy disabled");
                    modern=true;Assert((bool)physical.Invoke(null,null),"modern keyboard");
                    focused=false;Assert(!(bool)physical.Invoke(null,null),"modern focus");
                    tests+=5;
                }
            }
        }
        Console.WriteLine("PASS "+args.Length+" hosts, "+tests+" input checks");
    }
}
