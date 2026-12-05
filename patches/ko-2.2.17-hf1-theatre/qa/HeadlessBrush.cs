using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
class HeadlessBrush {
 static void Main(string[] args) {using(var m=ModuleDefinition.ReadModule(args[0])) {
 var brush=m.GetType("Noesis.SolidColorBrush").Methods.Single(x=>x.IsConstructor&&x.Parameters.Count==1&&x.Parameters[0].ParameterType.FullName=="Noesis.Color");
 // Only the paint resource needs a native renderer. Give the headless fixture a managed brush.
 var il=brush.Body.GetILProcessor();brush.Body.Instructions.Clear();brush.Body.ExceptionHandlers.Clear();
 il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Call,m.ImportReference(typeof(object).GetConstructor(Type.EmptyTypes)));il.Emit(OpCodes.Ret);
 var parse=m.GetType("Noesis.Geometry").Methods.Single(x=>x.Name=="Parse"&&x.Parameters.Count==1);var shape=parse.Body.GetILProcessor();
 parse.Body.Instructions.Clear();parse.Body.ExceptionHandlers.Clear();shape.Emit(OpCodes.Ldnull);shape.Emit(OpCodes.Ret);
 m.Write(args[1]);
 }}
}
