using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using AnchorChain;
using BepInEx.Logging;

namespace DCM90s.Balance105 {
    [ACPlugin("dcm90s.balance105.contract","DCM90s 1.0.5 Campaign Contract","0.4.1",
        new[]{"sonssam.seapower.dcm.kotlinunlock"},new[]{"dynamiccampaignmod"})]
    public sealed class Compat : IAnchorChainMod {
        internal const BindingFlags All = BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
        public const string NativeHash="c6b7b7b112b7547baf9498688c41cdb102aa1008a3d0c2ee8421062ebd4ae30c";
        public const string HostHash="cf93d31ae2f84a6539230f7f81ed481d2b44c8a2ef8cb4fda8b237ce9fb9589a";
        internal static readonly ManualLogSource Log=Logger.CreateLogSource("DCM90s Balance 105");
        internal static Assembly Find(string name){return AppDomain.CurrentDomain.GetAssemblies().SingleOrDefault(a=>a.GetName().Name==name);}
        public static bool Matches(Assembly a,string hash){
            if(a==null||String.IsNullOrEmpty(a.Location))return false;
            using(var s=File.OpenRead(a.Location))using(var sha=SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant()==hash;
        }
        public void TriggerEntryPoint(){
            try {
                var native=Find("DynamicCampaignMod");var host=Find("SeaPower.UnitUnlock");
                if(!Matches(native,NativeHash)||!Matches(host,HostHash)){Log.LogInfo("SKIP build");return;}
                var plugin=host.GetType("SeaPower.UnitUnlock.Plugin",true);
                var builds=(IDictionary)host.GetType("SeaPower.UnitUnlock.BuildInfo",true).GetField("Builds",All).GetValue(null);
                var id=native.ManifestModule.ModuleVersionId;
                if(builds.Contains(id))return;
                if((bool)plugin.GetField("attempted",All).GetValue(null)){Log.LogWarning("SKIP: 90s host already started; check load order");return;}
                // These three values describe independently checked bindings on the actual 1.0.5 assembly.
                var proto=builds[new Guid("5a13d34e-a1ed-413a-b2a0-c15bc3987794")];
                var type=proto.GetType();var career=native.GetType("DynamicCampaignMod.Core.Sim.CareerStarts",true);
                var factory=career.GetNestedType("<>c__DisplayClass23_0",All);
                var nested=career.GetNestedType("<>c__DisplayClass23_1",All);
                if(factory==null||nested==null||factory.GetField("catalog",All)==null||nested.GetField("side",All)==null)
                    throw new MissingMemberException("CareerStarts.Catalogue");
                var port=host.GetType("SeaPower.UnitUnlock.DcmYardOrder",true);
                var yards=native.GetType("DynamicCampaignMod.Core.Sim.Shipyards",true);
                var item=native.GetType("DynamicCampaignMod.Core.Data.CatalogueEntry",true);
                builds.Add(id,Activator.CreateInstance(type,All,null,new object[]{"DynamicCampaignMod.ModLog","<>c__DisplayClass23_",true},null));
                try {
                    port.GetMethod("Bind",All).Invoke(null,new object[]{yards,item});
                    var entryType=native.GetType("DynamicCampaignMod.Plugin",true);
                    plugin.GetMethod("ReadinessField",All).Invoke(null,new object[]{entryType});
                } catch {builds.Remove(id);throw;}
                Log.LogInfo("READY 1.0.5 campaign contract");
            } catch(Exception ex){Log.LogError(ex.GetBaseException());}
        }
    }
}
