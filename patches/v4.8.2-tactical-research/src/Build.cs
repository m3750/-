using System;using System.IO;using System.Linq;using System.Reflection;using Mono.Cecil;using Mono.Cecil.Cil;
class Graft{
 static void Main(string[] args){
  using(var m=ModuleDefinition.ReadModule(args[0])){
   var blob=m.GetType("SeaPower.UnitUnlock.Economy").Methods.Single(x=>x.Name=="InitProjects").Body.Instructions.Single(i=>i.OpCode==OpCodes.Ldstr && ((string)i.Operand).StartsWith("TVq"));
   using(var projects=ModuleDefinition.ReadModule(new MemoryStream(Convert.FromBase64String((string)blob.Operand)))){
    Rush.Add(projects);
    var refresh=projects.GetType("DCM90s.Projects.Board").Methods.Single(x=>x.Name=="Refresh");
    var ops=refresh.Body.Instructions;
    var skip=ops.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="Skip");
    var size=skip.Previous.Previous;var take=skip.Next;
    var count=ops.Single(i=>i.OpCode==OpCodes.Div && i.Previous.OpCode==OpCodes.Ldc_I4_6);
    if(size.OpCode!=OpCodes.Ldc_I4_6 || take.OpCode!=OpCodes.Ldc_I4_6 || count.Previous.Previous.Previous.OpCode!=OpCodes.Ldc_I4_5)throw new InvalidDataException("pagination changed");
    size.OpCode=take.OpCode=count.Previous.OpCode=OpCodes.Ldc_I4_5;
    count.Previous.Previous.Previous.OpCode=OpCodes.Ldc_I4_4;
    using(var stream=new MemoryStream()){projects.Write(stream);blob.Operand=Convert.ToBase64String(stream.ToArray());}
   }
   var markup=m.GetType("SeaPower.UnitUnlock.ResearchMarkup").Methods.SelectMany(x=>x.Body.Instructions).Single(i=>i.OpCode==OpCodes.Ldstr && ((string)i.Operand).Contains("ItemsSource=\"{Binding Singles}\""));
   if((string)markup.Operand!=File.ReadAllText(args[3]))throw new InvalidDataException("research layout changed");
   markup.Operand=File.ReadAllText(args[4]);
   foreach(var i in m.GetType("SeaPower.UnitUnlock.WideRoster").Methods.SelectMany(f=>f.Body.Instructions).Where(i=>i.OpCode==OpCodes.Ldstr && (string)i.Operand=="Reviewed campaign addition"))i.Operand="캠페인 추가 유닛";
   var fleet=m.GetType("SeaPower.UnitUnlock.FleetCatalog");
   var navigate=new FieldDefinition("Navigate482",Mono.Cecil.FieldAttributes.Public|Mono.Cecil.FieldAttributes.Static,m.ImportReference(typeof(Func<object,bool,bool>)));fleet.Fields.Add(navigate);
   foreach(bool career in new[]{false,true}){
    var f=m.GetType(career?"SeaPower.UnitUnlock.CareerUi":"SeaPower.UnitUnlock.ShopUi").Methods.Single(x=>x.Name==(career?"Click":"OrderPrefix"));
    var code=f.Body.GetILProcessor();var first=f.Body.Instructions[0];
    foreach(var op in new[]{Instruction.Create(OpCodes.Ldsfld,navigate),Instruction.Create(OpCodes.Brfalse,first),Instruction.Create(OpCodes.Ldsfld,navigate),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(career?OpCodes.Ldc_I4_1:OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Callvirt,m.ImportReference(typeof(Func<object,bool,bool>).GetMethod("Invoke"))),Instruction.Create(OpCodes.Brtrue,first),Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ret)})code.InsertBefore(first,op);
   }
   var method=m.GetType("SeaPower.UnitUnlock.FleetCatalog").Methods.Single(x=>x.Name=="InstallFleet");
   var il=method.Body.GetILProcessor();var ret=method.Body.Instructions.Last();if(ret.OpCode!=OpCodes.Ret)throw new Exception();
   var type=typeof(Type);var asm=typeof(Assembly);
   var start=Instruction.Create(OpCodes.Ldarg_0);ret.OpCode=OpCodes.Nop;
   il.Append(start);var done=Instruction.Create(OpCodes.Ret);il.Append(Instruction.Create(OpCodes.Brfalse,done));
   il.Append(Instruction.Create(OpCodes.Ldstr,Convert.ToBase64String(File.ReadAllBytes(args[2]))));
   il.Append(Instruction.Create(OpCodes.Call,m.ImportReference(typeof(Convert).GetMethod("FromBase64String"))));
   il.Append(Instruction.Create(OpCodes.Call,m.ImportReference(asm.GetMethod("Load",new[]{typeof(byte[])}))));
   il.Append(Instruction.Create(OpCodes.Ldstr,"DCM90s.Patch482.Fixes"));il.Append(Instruction.Create(OpCodes.Callvirt,m.ImportReference(asm.GetMethod("GetType",new[]{typeof(string)}))));
   il.Append(Instruction.Create(OpCodes.Ldstr,"Boot"));il.Append(Instruction.Create(OpCodes.Callvirt,m.ImportReference(type.GetMethod("GetMethod",new[]{typeof(string)}))));
   il.Append(Instruction.Create(OpCodes.Ldnull));il.Append(Instruction.Create(OpCodes.Ldc_I4_2));il.Append(Instruction.Create(OpCodes.Newarr,m.TypeSystem.Object));
   il.Append(Instruction.Create(OpCodes.Dup));il.Append(Instruction.Create(OpCodes.Ldc_I4_0));il.Append(Instruction.Create(OpCodes.Ldarg_1));il.Append(Instruction.Create(OpCodes.Stelem_Ref));
   il.Append(Instruction.Create(OpCodes.Dup));il.Append(Instruction.Create(OpCodes.Ldc_I4_1));il.Append(Instruction.Create(OpCodes.Call,m.ImportReference(asm.GetMethod("GetExecutingAssembly"))));il.Append(Instruction.Create(OpCodes.Stelem_Ref));
   il.Append(Instruction.Create(OpCodes.Callvirt,m.ImportReference(typeof(MethodBase).GetMethod("Invoke",new[]{typeof(object),typeof(object[])}))));il.Append(Instruction.Create(OpCodes.Pop));il.Append(done);
   m.Write(args[1]);
  }
 }
}
