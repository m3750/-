using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Append one call after the host has populated its own roster.
internal static class ExtendRoster {
    const string Marker = "AddDcmThreeShips489";
    static readonly string[] Keys = {"wp_rkr_brezhnev", "wp_bpk_azov", "wp_rkr_lider"};
    static int Main(string[] args) {
        try {
            Apply(args[0], args[1], args[2]);
            return 0;
        } catch (Exception e) {
            Console.Error.WriteLine(e.Message);
            return 1;
        }
    }
    static void Apply(string input, string output, string table) {
        // Use the char[] overload on .NET Framework and retain empty roster columns.
        var delimiter = new[] { '\t' };
        var rows = File.ReadAllLines(table).Select(line => line.Split(delimiter, StringSplitOptions.None)).ToArray();
        if (rows.Length != 3 || rows.Any(row => row.Length != 9) ||
            !rows.Select(row => row[0]).OrderBy(k => k).SequenceEqual(Keys.OrderBy(k => k)))
            throw new InvalidDataException("Invalid add-on table.");
        using (var mod = ModuleDefinition.ReadModule(input)) {
            var host = mod.GetType("SeaPower.UnitUnlock.WideRoster");
            if (host == null || mod.GetType("SeaPower.UnitUnlock.RosterAdmission") == null ||
                mod.GetType("SeaPower.UnitUnlock.LegacyRegistry") == null)
                throw new InvalidDataException("Unsupported DCM90s assembly.");
            var fields = host.Fields.Single(f => f.Name == "Rows" && f.IsStatic &&
                f.FieldType.FullName == "System.Collections.Generic.Dictionary`2<System.String,System.String[]>");
            var ctor = host.Methods.Single(m => m.IsConstructor && m.IsStatic);
            var code = ctor.Body.Instructions;
            if (code.Last().OpCode != OpCodes.Ret || code.Count(i => i.OpCode == OpCodes.Ret) != 1 ||
                !code.Any(i => i.OpCode == OpCodes.Stsfld && ((FieldReference)i.Operand).FullName == fields.FullName))
                throw new InvalidDataException("Unsupported roster initializer.");
            var existing = host.Methods.SingleOrDefault(m => m.Name == Marker);
            if (existing != null) {
                if (code[code.Count-2].OpCode != OpCodes.Call || ((MethodReference)code[code.Count-2].Operand).FullName != existing.FullName ||
                    !existing.Body.Instructions.Where(i => i.OpCode == OpCodes.Ldstr).Select(i => (string)i.Operand)
                        .SequenceEqual(rows.SelectMany(row => new[]{row[0]}.Concat(row))))
                    throw new InvalidDataException("Existing roster extension conflicts.");
                File.Copy(input, output);
                return;
            }
            if (code.Any(i => i.OpCode == OpCodes.Ldstr && Keys.Contains(i.Operand as string)))
                throw new InvalidDataException("A ship ID is already registered.");
            var add = code.Where(i => i.OpCode == OpCodes.Callvirt).Select(i => (MethodReference)i.Operand)
                .First(m => m.Name == "Add" && m.DeclaringType.FullName == fields.FieldType.FullName);
            var helper = new MethodDefinition(Marker, MethodAttributes.Private | MethodAttributes.Static, mod.TypeSystem.Void);
            host.Methods.Add(helper);
            var il = helper.Body.GetILProcessor();
            foreach (var row in rows) {
                il.Emit(OpCodes.Ldsfld, fields);
                il.Emit(OpCodes.Ldstr, row[0]);
                il.Emit(OpCodes.Ldc_I4, row.Length);
                il.Emit(OpCodes.Newarr, mod.TypeSystem.String);
                for (int j=0; j<row.Length; ++j) {
                    il.Emit(OpCodes.Dup);
                    il.Emit(OpCodes.Ldc_I4,j);
                    il.Emit(OpCodes.Ldstr,row[j]);
                    il.Emit(OpCodes.Stelem_Ref);
                }
                il.Emit(OpCodes.Callvirt,add);
            }
            il.Emit(OpCodes.Ret);
            ctor.Body.GetILProcessor().InsertBefore(code.Last(),Instruction.Create(OpCodes.Call,helper));
            mod.Write(output);
        }
    }
}
