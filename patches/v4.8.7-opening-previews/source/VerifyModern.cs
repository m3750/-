using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Mono.Cecil;
class VerifyModern {
    static void Main(string[] args){
        var input=Assembly.LoadFrom(args[0]);
        var kb=input.GetType("UnityEngine.InputSystem.Keyboard");
        var button=input.GetType("UnityEngine.InputSystem.AnyKeyControl");
        var instance=Activator.CreateInstance(kb);
        var current=kb.GetProperty("current");
        var key=Activator.CreateInstance(button);
        kb.GetProperty("anyKey").SetValue(instance,key,null);
        foreach(var file in args.Skip(1)){
            using(var m=ModuleDefinition.ReadModule(file)){
                var helper=m.GetType("SeaPower.UnitUnlock.OpeningModernKeyboard");
                foreach(var t in m.Types.ToArray()) if(t!=helper && t.Name!="<Module>")m.Types.Remove(t);
                m.Assembly.CustomAttributes.Clear();m.CustomAttributes.Clear();m.Resources.Clear();
                m.Assembly.Name.Name="Optional"+Guid.NewGuid().ToString("N");
                using(var buf=new MemoryStream()){
                    m.Write(buf);
                    var test=Assembly.Load(buf.ToArray()).GetType(helper.FullName).GetMethod("Pressed");
                    current.SetValue(null,null,null);
                    if((bool)test.Invoke(null,null))throw new Exception("Null keyboard");
                    current.SetValue(null,instance,null);
                    foreach(bool state in new[]{false,true,false,true}){
                        button.GetProperty("wasPressedThisFrame").SetValue(key,state,null);
                        if((bool)test.Invoke(null,null)!=state)throw new Exception("Modern keyboard failed");
                    }
                }
            }
        }
        Console.WriteLine("PASS optional backend on "+(args.Length-1)+" hosts including keyboard unavailable and edge transitions");
    }
}
