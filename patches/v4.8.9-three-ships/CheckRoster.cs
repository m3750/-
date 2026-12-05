using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
class CheckRoster {
    const BindingFlags All = BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
    static int Main(string[] args) {
        var root = Path.GetFullPath(args[0]);
        var a = Assembly.LoadFile(Path.Combine(root,"SeaPower.UnitUnlock.dll"));
        var t = a.GetType("SeaPower.UnitUnlock.LegacyRegistry",true);
        var policy = a.GetType("SeaPower.UnitUnlock.ResearchPolicy",true);
        var guest = a.GetType("SeaPower.UnitUnlock.CuratedRoster",true);
        var index = t.GetMethod("Load",All).Invoke(null,new object[]{root});
        var entries = (IDictionary)index.GetType().GetField("Nations",All).GetValue(index);
        var soviet = ((IEnumerable)entries["Soviet"]).Cast<object>().ToArray();
        var delimiter = new[] { '\t' };
        foreach (var row in File.ReadAllLines(args[1])) {
            var w = row.Split(delimiter, StringSplitOptions.None);
            var x = soviet.Single(v=>(string)v.GetType().GetField("Unit",All).GetValue(v)==w[0]);
            var it = x.GetType();
            var cap = (int)it.GetField("Cap",All).GetValue(x);
            var start = (int)it.GetField("Year",All).GetValue(x);
            var stage = it.GetField("Stage",All).GetValue(x);
            var der = (bool)it.GetField("Derivative",All).GetValue(x);
            if (cap!=1 || start!=Int32.Parse(w[6]) || !(bool)guest.GetMethod("Eligible",All).Invoke(null,new object[]{w[0],1985}))
                throw new Exception("Unexpected campaign policy " + w[0]);
            Console.WriteLine(w[0]+" year="+start+" cap="+cap+" stage="+stage+" base1972="+
              policy.GetMethod("PriceFor",All).Invoke(null,new object[]{1972,start,der,stage})+" base1985="+
              policy.GetMethod("PriceFor",All).Invoke(null,new object[]{1985,start,der,stage}));
        }
        return 0;
    }
}
