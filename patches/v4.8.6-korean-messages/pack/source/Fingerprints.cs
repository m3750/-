using System;
using System.IO;
using System.Reflection;
class Fingerprints {
    const BindingFlags Flags=BindingFlags.Instance|BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
    static void Main(string[] args) {
        var game=Assembly.LoadFrom(args[0]);
        var ko=Assembly.LoadFrom(args[1]);
        var fingerprint=ko.GetType("SONSSAM.SeaPower.Korean.Carry104").GetMethod("Fingerprint",Flags);
        foreach (var line in File.ReadAllLines(args[2])) {
            var pair=line.Split('\t');
            var method=game.GetType(pair[0],true).GetMethod(pair[1],Flags);
            Console.WriteLine(line+"\t"+fingerprint.Invoke(null,new object[]{method}));
        }
    }
}
