using System;
using System.Text;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using AnchorChain;
using BepInEx.Logging;
using HarmonyLib;

namespace DCM90s.DeckOptions {
    [ACPlugin("dcm90s.balance105.deck","DCM90s Nimitz Wings","0.0.3",new string[]{},new string[]{"dynamiccampaignmod","sonssam.seapower.dcm.kotlinunlock"})]
    public class Entry:IAnchorChainMod {
        const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
        const string Key="DCM90NimitzLayout03";
        static readonly ManualLogSource Log=Logger.CreateLogSource("DCM90s Deck Options");
        static readonly HashSet<string> hulls=new HashSet<string>("usn_cvn_nimitz usn_cvn_nimitz_2000s usn_cvn_nimitz_2025 d9_usn_cvn_nimitz_a0065e d9_usn_cvn_nimitz_a0065e_e d9_review_890_usn_cvn_nimitz_2000s d9_review_892_usn_cvn_nimitz_2025".Split());
        static readonly string[][] candidates={
            "usn_fa-18c usn_fa-18c(n) usn_fa_18c_rsa usn_fa-18d usn_fa_18d_rsa d9_review_2101_usn_fa_18c_rsa d9_review_2095_usn_fa-18d".Split(),
            "usn_ea-6b usn_ea-6b_late usn_ea-6b_udp_1 usn_ea_6b_96 d9_usn_ea-6b_29452b d9_usn_ea-6b_29452b_e d9_review_2055_usn_ea-6b_late d9_review_2058_usn_ea_6b_96".Split(),
            "usn_e-2d d9_review_2050_usn_e-2d_us d9_usn_e-2d_81b452_e".Split()
        };
        static readonly string[][] donors={
            "usn_f-14a usn_f-14b usn_f-14d usn_fa-18a usn_fa-18c usn_fa-18e usn_fa-18f usn_fa-18a+ usn_fa-18e_blk3 usn_fa-18f_blk3 d9_usn_fa-18a_99fa73 d9_review_2096_usn_fa-18e d9_review_2098_usn_fa-18f".Split(),
            "usn_ea-18g usn_ea-18g_2020 d9_review_2052_usn_ea-18g".Split(),
            "usn_e-2a usn_e-2c usn_e-2c_0 usn_e-2c_udp_1 usn_e_2c_group2_plus d9_usn_e-2c_476d9b d9_review_2048_usn_e-2c_0".Split()
        };
        static readonly ConditionalWeakTable<object,Dictionary<string,int>> slots=new ConditionalWeakTable<object,Dictionary<string,int>>();
        static MethodInfo full,unitInfo,price,ready,registered,aboardMethod,aloftMethod,shipLookup,airLookup,wingOf;
        static bool installed;
        static object V(object o,string f){return o.GetType().GetField(f,B).GetValue(o);}
        static void Set(object o,string f,object v){o.GetType().GetField(f,B).SetValue(o,v);}
        static MethodInfo M(Type t,string n,int count){return t.GetMethods(B).Single(m=>m.Name==n&&m.GetParameters().Length==count);}
        static void Hook(Harmony h,MethodInfo target,string pre,string post) {
            Func<string,HarmonyMethod> make=s=>s==null?null:new HarmonyMethod(typeof(Entry).GetMethod(s,B));
            h.Patch(target,make(pre),make(post),null,null,null);
        }
        public void TriggerEntryPoint(){
            if(installed)return;
            var all=AppDomain.CurrentDomain.GetAssemblies();
            var game=all.FirstOrDefault(a=>a.GetName().Name=="DynamicCampaignMod");
            var mod=all.FirstOrDefault(a=>a.GetName().Name=="SeaPower.UnitUnlock");
            if(!DCM90s.Balance105.Compat.Matches(game,DCM90s.Balance105.Compat.NativeHash)||!DCM90s.Balance105.Compat.Matches(mod,DCM90s.Balance105.Compat.HostHash))return;
            var h=new Harmony("dcm90s.balance105.deck");
            try {
                var yards=game.GetType("DynamicCampaignMod.Core.Sim.Shipyards",true);
                var wings=game.GetType("DynamicCampaignMod.Core.Sim.CarrierWings",true);
                var save=game.GetType("DynamicCampaignMod.Core.State.CampaignSave",true);
                var catalog=game.GetType("DynamicCampaignMod.Core.Data.IUnitCatalog",true);
                shipLookup=M(catalog,"Ship",1);airLookup=M(catalog,"Aircraft",1);wingOf=M(wings,"WingOf",2);
                ready=M(mod.GetType("SeaPower.UnitUnlock.Economy",true),"ProjectReadyForOrder03",4);
                registered=M(mod.GetType("SeaPower.UnitUnlock.ResearchPolicy",true),"Find",2);
                full=M(wings,"Full",2);unitInfo=M(yards,"AircraftOf",1);price=M(yards,"WingPriceOf",3);
                Hook(h,M(yards,"WingFor",1),null,"Options");
                Hook(h,M(yards,"WingRefusal",2),null,"Refusal");
                Hook(h,M(wings,"JoinWith",4),"Joining",null);
                Hook(h,full,null,"Full");
                var air=game.GetType("DynamicCampaignMod.Core.Sim.CarrierAir",true);
                aboardMethod=M(wings,"Aboard",2);aloftMethod=M(wings,"AloftOf",3);
                Hook(h,M(air,"Carries",2),null,"Carries");
                Hook(h,M(air,"Room",3),null,"Room");
                Hook(h,M(wings,"Give",4),"Arrival",null);
                Hook(h,M(save,"Write",2),null,"Save");
                Hook(h,M(save,"Read",4),null,"Load");
                installed=true;Log.LogInfo("READY · 니미츠급 함재기 선택");
            }catch(Exception e){h.UnpatchSelf();Log.LogError(e);}
        }
        static bool Nimitz(object o,string field){return o!=null&&hulls.Contains((string)V(o,field));}
        internal static int Family(string t){for(int i=0;i<candidates.Length;i++)if(Array.IndexOf(candidates[i],t)>=0||Array.IndexOf(donors[i],t)>=0)return i;return -1;}
        static bool Candidate(string t){return candidates.Any(a=>Array.IndexOf(a,t)>=0);}
        static Dictionary<string,int> Native(IEnumerable<ValueTuple<string,int>> original){
            return original.GroupBy(v=>v.Item1).ToDictionary(g=>g.Key,g=>g.Sum(v=>v.Item2),StringComparer.Ordinal);
        }
        static readonly ConditionalWeakTable<object,Dictionary<string,int>> added=new ConditionalWeakTable<object,Dictionary<string,int>>();
        static void Options(object __instance,object __0,object __result){
            if(!Nimitz(__0,"unit"))return;
            var rows=(IList)__result;if(rows==null||rows.Count==0)return;
            var original=rows.Cast<object>().ToDictionary(x=>(string)V(x,"Type"),x=>(int)V(x,"Full"));
            var extension=new Dictionary<string,int>();added.Remove(rows);added.Add(rows,extension);
            string side=(string)V(__0,"side");Type row=rows[0].GetType();
            foreach(var list in candidates)foreach(var id in list){
                if(original.ContainsKey(id))continue;
                int cap=original.Where(v=>Family(v.Key)==Family(id)).Sum(v=>v.Value);if(cap<=0)continue;
                object[] args={side,id,null};
                if(unitInfo.Invoke(__instance,new object[]{id})==null)continue;
                price.Invoke(__instance,args);
                // Only a genuine, priced US catalogue entry can be selected.
                if(args[2]==null||!Equals(V(args[2],"nation"),"US")||!Equals(V(args[2],"unit"),id))continue;
                object choice=Activator.CreateInstance(row,true);Set(choice,"Type",id);Set(choice,"Full",cap);Set(choice,"Helicopter",false);
                rows.Add(choice);extension.Add(id,cap);
            }
        }
        internal static Dictionary<string,int> Allocate(Dictionary<string,int> baseline, IDictionary<string,int> wanted){
            var layout=new Dictionary<string,int>(baseline,StringComparer.Ordinal);
            foreach(var entry in wanted.OrderBy(p=>p.Key,StringComparer.Ordinal)){
                if(entry.Value<=0||baseline.ContainsKey(entry.Key)||!Candidate(entry.Key))continue;
                int left=entry.Value;
                foreach(var donor in baseline.Keys.Where(k=>Family(k)==Family(entry.Key)).OrderBy(k=>k,StringComparer.Ordinal)){
                    int reserved;wanted.TryGetValue(donor,out reserved);
                    int amount=Math.Min(left,Math.Max(0,layout[donor]-Math.Max(0,reserved)));
                    layout[donor]-=amount;left-=amount;if(left==0)break;
                }
                if(left!=0)return null;
                layout[entry.Key]=entry.Value;
            }
            return layout;
        }
        static void Refusal(object __instance,object __0,object __1,ref string __result){
            if(__result!=null||__1==null||!Nimitz(__0,"unit"))return;
            var want=((IEnumerable<KeyValuePair<string,int>>)__1).ToDictionary(x=>x.Key,x=>x.Value);
            var rows=(IList)M(__instance.GetType(),"WingFor",1).Invoke(__instance,new[]{__0});
            Dictionary<string,int> ext;if(!added.TryGetValue(rows,out ext)||!ext.Keys.Any(k=>want.ContainsKey(k)&&want[k]>0))return;
            var cap=rows.Cast<object>().Where(x=>!ext.ContainsKey((string)V(x,"Type"))).ToDictionary(x=>(string)V(x,"Type"),x=>(int)V(x,"Full"));
            if(Allocate(cap,want)==null){__result="같은 역할의 함재기 정원을 초과했습니다.";return;}
            foreach(string k in ext.Keys.Where(k=>want.ContainsKey(k)&&want[k]>0)){
                if(registered.Invoke(null,new object[]{"US",k})!=null&&!(bool)ready.Invoke(null,new[]{V(__instance,"_state"),V(__0,"side"),k,"US"})){
                    __result="선택한 함재기의 연구를 먼저 완료하세요.";return;
                }
            }
        }
        static void Joining(object __1,object __2,object __3){
            if(__3==null||!Nimitz(__2,"UnitIni"))return;
            var original=Native((List<ValueTuple<string,int>>)full.Invoke(null,new[]{__1,__2}));
            var want=((IEnumerable<KeyValuePair<string,int>>)__3).ToDictionary(x=>x.Key,x=>x.Value);
            if(!want.Any(x=>x.Value>0&&!original.ContainsKey(x.Key)&&Candidate(x.Key)))return;
            var next=Allocate(original,want);if(next==null)return;
            var delta=next.Where(v=>!original.ContainsKey(v.Key)||original[v.Key]!=v.Value)
                .ToDictionary(v=>v.Key,v=>v.Value-(original.ContainsKey(v.Key)?original[v.Key]:0));
            slots.Remove(__2);slots.Add(__2,delta);
        }
        static void Full(object __1,ref List<ValueTuple<string,int>> __result){
            Dictionary<string,int> change;
            if(__1==null||__result==null||!slots.TryGetValue(__1,out change))return;
            var caps=Native(__result);
            if(change.Any(x=>(!caps.ContainsKey(x.Key)&&x.Value<0)||(caps.ContainsKey(x.Key)&&caps[x.Key]+x.Value<0)))return;
            foreach(var pair in change)caps[pair.Key]=(caps.ContainsKey(pair.Key)?caps[pair.Key]:0)+pair.Value;
            __result=caps.Where(x=>x.Value>0).Select(x=>new ValueTuple<string,int>(x.Key,x.Value)).ToList();
        }
        sealed class Route { public object State, Db; }
        static readonly ConditionalWeakTable<object,Route> routes=new ConditionalWeakTable<object,Route>();
        static object Ship(object db,string key){return shipLookup.Invoke(db,new object[]{key});}
        static object Air(object db,string key){return airLookup.Invoke(db,new object[]{key});}
        static bool Track(object air,object hull,string type,out object spec){
            spec=null;
            if(!Nimitz(hull,"UnitIni")||Family(type)<0)return false;
            object db=V(air,"_catalog");spec=Ship(db,(string)V(hull,"UnitIni"));if(spec==null)return false;
            Route r=routes.GetValue(hull,x=>new Route());r.State=V(air,"_state");r.Db=db;
            return true;
        }
        static void Carries(object __instance,object __0,string __1,ref bool __result){
            object spec;
            if(!Track(__instance,__0,__1,out spec)||__result||!Candidate(__1))return;
            var r=routes.GetValue(__0,x=>new Route());
            __result=Air(r.Db,__1)!=null&&Native((List<ValueTuple<string,int>>)full.Invoke(null,new[]{spec,__0})).Any(x=>Family(x.Key)==Family(__1)&&x.Value>0);
        }
        static Dictionary<string,int> Vacancies(object state,object spec,object hull,string type,object ignored,bool inbound){
            var caps=Native((List<ValueTuple<string,int>>)full.Invoke(null,new[]{spec,hull}));
            var aboard=Native((List<ValueTuple<string,int>>)aboardMethod.Invoke(null,new[]{spec,hull}));
            caps=caps.Where(x=>Family(x.Key)==Family(type)).ToDictionary(x=>x.Key,x=>x.Value);
            foreach(var key in caps.Keys.ToArray()){
                int n;aboard.TryGetValue(key,out n);caps[key]-=n+(int)aloftMethod.Invoke(null,new[]{state,hull,key});
            }
            if(inbound)foreach(string collection in new[]{"Flights","PendingFlights"})
                foreach(object f in (IEnumerable)V(state,collection)){
                    if(ReferenceEquals(f,ignored))continue;
                    var order=V(f,"Rebase");string key=V(f,"UnitIni") as string;
                    if(order==null||Family(key)!=Family(type)||!Equals(V(order,"ToHullId"),V(hull,"Id")))continue;
                    if(!caps.ContainsKey(key))caps[key]=0;
                    caps[key]-=((ICollection)V(f,"Airframes")).Count;
                }
            return caps;
        }
        static void Room(object __instance,object __0,string __1,object __2,ref int __result){
            object spec;if(!Track(__instance,__0,__1,out spec))return;
            var r=routes.GetValue(__0,x=>new Route());
            if(Air(r.Db,__1)==null)return;
            var free=Vacancies(r.State,spec,__0,__1,__2,true);
            if(free.Count==0)return;
            int shared=Math.Max(0,free.Values.Sum());
            __result=Candidate(__1)?shared:Math.Min(__result,shared);
        }
        static void Arrival(object __0,object __1,string __2,int __3){
            Route r;
            if(__3<=0||!Nimitz(__1,"UnitIni")||!Candidate(__2)||!routes.TryGetValue(__1,out r)||Air(r.Db,__2)==null)return;
            var free=Vacancies(r.State,__0,__1,__2,null,false);
            if(free.Count==0)return;
            int own;free.TryGetValue(__2,out own);int need=Math.Max(0,Math.Min(__3,free.Values.Sum())-Math.Max(0,own));
            if(need<=0)return;
            // A missing counter in a materialized wing means "full" to DCM. Record
            // the old onboard count before presenting any newly transferred slots.
            var oldAboard=Native((List<ValueTuple<string,int>>)aboardMethod.Invoke(null,new[]{__0,__1}));
            object wing=wingOf.Invoke(null,new[]{__0,__1});
            var stock=(IDictionary)V(wing,"Aircraft");
            if(!stock.Contains(__2)){
                int n;oldAboard.TryGetValue(__2,out n);stock[__2]=n;
            }
            var delta=slots.GetValue(__1,x=>new Dictionary<string,int>());
            foreach(var pair in free.OrderBy(x=>x.Key,StringComparer.Ordinal)){
                if(pair.Key==__2||pair.Value<=0)continue;
                int move=Math.Min(need,pair.Value);int d;
                delta.TryGetValue(pair.Key,out d);delta[pair.Key]=d-move;
                delta.TryGetValue(__2,out d);delta[__2]=d+move;need-=move;
                if(need==0)break;
            }
            foreach(var k in delta.Where(x=>x.Value==0).Select(x=>x.Key).ToArray())delta.Remove(k);
        }
        static IEnumerable<object> Ships(object state){
            foreach(object group in (IEnumerable)V(state,"TaskForces"))foreach(object ship in (IEnumerable)V(group,"Ships"))
                if(Nimitz(ship,"UnitIni"))yield return ship;
        }
        static void Save(object __0,ref string __result){
            if(__0==null||__result==null)return;
            var lines=new List<string>();
            foreach(object ship in Ships(__0)){
                Dictionary<string,int> d;if(!slots.TryGetValue(ship,out d))continue;
                foreach(var p in d.OrderBy(x=>x.Key,StringComparer.Ordinal))
                    lines.Add(String.Join("\t",V(ship,"Id"),V(ship,"UnitIni"),p.Key,p.Value));
            }
            if(lines.Count==0)return;
            int end=__result.LastIndexOf('}');if(end<1)throw new InvalidDataException("DCM 저장 형식 오류");
            string data=Convert.ToBase64String(Encoding.UTF8.GetBytes(String.Join("\n",lines)));
            __result=__result.Insert(end,(__result.Substring(0,end).TrimEnd().EndsWith("{")?"":",")+"\""+Key+"\":\""+data+"\"");
        }
        static void Load(string __0,object __result){
            if(__result==null||String.IsNullOrEmpty(__0))return;
            string raw;bool duplicate;FindField(__0,out raw,out duplicate);
            if(raw==null||duplicate||raw.Length<2||raw[0]!='"'||raw[raw.Length-1]!='"')return;
            var records=new Dictionary<int,Dictionary<string,int>>();
            var ships=Ships(__result).ToDictionary(h=>(int)V(h,"Id"));
            try{
                foreach(string line in Encoding.UTF8.GetString(Convert.FromBase64String(raw.Substring(1,raw.Length-2))).Split('\n')){
                    string[] f=line.Split('\t');int id,n;object ship;
                    if(f.Length!=4||!Int32.TryParse(f[0],out id)||!Int32.TryParse(f[3],out n)||n<=-1000||n>=1000||Family(f[2])<0)return;
                    if(!ships.TryGetValue(id,out ship)||!Equals(V(ship,"UnitIni"),f[1]))continue;
                    if(!records.ContainsKey(id))records[id]=new Dictionary<string,int>();
                    if(records[id].ContainsKey(f[2]))return;
                    records[id].Add(f[2],n);
                }
            }catch(FormatException){return;}
            foreach(var r in records){
                if(r.Value.GroupBy(x=>Family(x.Key)).Any(g=>g.Sum(x=>x.Value)!=0))continue;
                slots.Remove(ships[r.Key]);slots.Add(ships[r.Key],r.Value);
            }
        }
        private static int Space(string s,int i) { while (i<s.Length && Char.IsWhiteSpace(s[i])) i++; return i; }
        private static int StringEnd(string s,int i)
        {
            for (i++;i<s.Length;i++)
            { if (s[i]=='\\') { i++; continue; } if (s[i]=='"') return i+1; }
            return s.Length;
        }
        private static int ValueEnd(string s,int i)
        {
            if (i>=s.Length) return i;
            if (s[i]=='"') return StringEnd(s,i);
            if (s[i]!='{' && s[i]!='[')
            { while (i<s.Length && s[i]!=',' && s[i]!='}' && !Char.IsWhiteSpace(s[i])) i++; return i; }
            int depth=0;
            for (;i<s.Length;i++)
            {
                char c=s[i];
                if (c=='"') { i=StringEnd(s,i)-1; continue; }
                if (c=='{' || c=='[') depth++;
                else if ((c=='}' || c==']') && --depth==0) return i+1;
            }
            return i;
        }
        private static void FindField(string s,out string raw,out bool ambiguous)
        {
            raw=null; ambiguous=false;
            if (s.IndexOf(Key,StringComparison.Ordinal)<0) return; // Ordinary pre-mod save.
            int i=Space(s,0); if (i>=s.Length || s[i]!='{') return;
            for (i=Space(s,i+1);i<s.Length && s[i]!='"' && s[i]!='}';) { ambiguous=true; return; }
            while (i<s.Length && s[i]=='"')
            {
                int end=StringEnd(s,i);
                bool key=end-i==Key.Length+2 && String.CompareOrdinal(s,i+1,Key,0,Key.Length)==0;
                i=Space(s,end); if (i>=s.Length || s[i]!=':') { ambiguous=true; return; }
                int from=Space(s,i+1); int after=ValueEnd(s,from);
                if (key)
                {
                    if (raw!=null || after<=from) { ambiguous=true; return; }
                    raw=s.Substring(from,after-from);
                }
                i=Space(s,after);
                if (i<s.Length && s[i]=='}') return;
                if (i>=s.Length || s[i]!=',') { ambiguous=true; return; }
                i=Space(s,i+1);
            }
        }
    }
}
