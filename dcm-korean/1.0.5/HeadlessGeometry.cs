using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
// Only used on temporary test copies without the native Noesis renderer.
class HeadlessGeometry {
    static void Main(string[] args) {
        using(var m=ModuleDefinition.ReadModule(args[0])) {
            var parse=m.GetType("Noesis.Geometry").Methods.Single(x=>x.Name=="Parse"&&x.Parameters.Count==1);
            parse.Body=new MethodBody(parse);
            parse.Body.Instructions.Add(Instruction.Create(OpCodes.Ldnull));
            parse.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
            m.Write(args[1]);
        }
    }
}
