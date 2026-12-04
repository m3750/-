using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text;
using System.Text.RegularExpressions;
using HarmonyLib;

namespace DCM90s.Patch482 {
public static class Fixes {
    const BindingFlags All = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
    static Assembly host;
    static Type panel, catalog;
    static MethodInfo log, missionIni, sceneInstance, hasSection;
    static readonly HashSet<string> campaigns = new HashSet<string> {
        "bungalow.atlantic_1972_hold_the_gap","bungalow.atlantic_1972_red_storm_rising","bungalow.east_asia_1985","bungalow.pacific_1985_red_tide"};
    static readonly ConditionalWeakTable<object, Dictionary<int, Ring>> intel = new ConditionalWeakTable<object, Dictionary<int, Ring>>();
    static readonly List<WeakReference> sessions = new List<WeakReference>();
    static readonly CultureInfo inv = CultureInfo.InvariantCulture;
    public struct Ring {public double Lat,Lon,Nm;}
    static object Read(object o,string k) {
        if(o==null)return null;
        var t=o as Type??o.GetType(); var target=o is Type?null:o;
        var f=AccessTools.Field(t,k);
        if(f!=null)return f.GetValue(target);
        var p=AccessTools.Property(t,k);return p==null?null:p.GetValue(target,null);
    }
    static void Write(object o,string k,object value) {
        var f=AccessTools.Field(o.GetType(),k);
        if(f!=null)f.SetValue(o,value);else AccessTools.Property(o.GetType(),k).SetValue(o,value,null);
    }
    static MethodInfo Method(Type t,string k,int count) {return t.GetMethods(All).Single(x=>x.Name==k && !x.IsGenericMethodDefinition && x.GetParameters().Length==count);}
    static object Call(object o,string k,params object[] args){return Method(o as Type??o.GetType(),k,args.Length).Invoke(o is Type?null:o,args);}
    static IEnumerable<object> Items(object o){return o is IEnumerable?((IEnumerable)o).Cast<object>():Enumerable.Empty<object>();}
    static Assembly Engine(){return AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a=>a.GetName().Name=="Seapower-Scripts")??Assembly.Load("Seapower-Scripts");}
    static Type Mod(string k){return host.GetType("SeaPower.UnitUnlock."+k,true);}
    static void Note(string msg){if(log!=null)log.Invoke(null,new object[]{"DCM90s 4.8.2 "+msg});}
    static void Hook(Harmony h,MethodBase m,string before,string after){
        Func<string,HarmonyMethod> hm=n=>n==null?null:new HarmonyMethod(typeof(Fixes).GetMethod(n,All)){after=new[]{"seapower.dcm90s.world.480"}};
        h.Patch(m,hm(before),hm(after));
    }
    public static void Boot(Assembly dcm,Assembly mod) {
        host=mod;log=Mod("BootReport").GetMethod("Record",All);
        foreach(string part in new[]{"map","research","balance","korean","pictures","intel-text"}){
            var h=new Harmony("seapower.dcm90s.482."+part);
            try{
                if(part=="map"){
                    var view=dcm.GetType("DynamicCampaignMod.UI.Contact.DeploymentViewModel",true);
                    Hook(h,view.GetConstructors(All).Single(c=>c.GetParameters().Length==11),null,"Capture");
                    Hook(h,Method(view,"OnGroupsChanged",0),null,"Capture");
                    var writer=dcm.GetType("DynamicCampaignMod.Game.Battle.MissionWriter",true);
                    Hook(h,writer.GetMethods(All).Single(m=>m.Name=="Text" && m.GetParameters()[0].ParameterType.Name=="BattlePlan"),null,"WriteMission");
                }else if(part=="research"){
                    panel=Mod("ResearchPanel");catalog=Mod("Catalog");
                    var session=panel.GetNestedType("Session",All);
                    Hook(h,session.GetConstructors(All).Single(c=>c.GetParameters().Length==1),null,"Remember");
                    var fleet=Mod("FleetCatalog");
                    Hook(h,Method(fleet,"GuideShop",2),null,"ShopButton");Hook(h,Method(fleet,"GuideCareer",4),null,"CareerButton");
                    fleet.GetField("Navigate482",All).SetValue(null,(Func<object,bool,bool>)Click);
                }else if(part=="intel-text"){
                    LoadNames("sensors.gz",sensorNames);
                    var game=Engine();
                    var language=game.GetType("SeaPower.LanguageResourceHandler",true);
                    Hook(h,Method(language,"getSignatureName",2),null,"Signature");
                    var col=game.GetType("SeapowerUI.ViewModels.SignaturesViewModel+SignatureColumn",true);
                    Hook(h,Method(col,"set_SignatureName",1),"Heading",null);
                    var candidate=game.GetType("SeapowerUI.ViewModels.SignaturesViewModel+SignatureCandidate",true);
                    Hook(h,Method(candidate,"get_ClassName",0),null,"CandidateTitle");
                }else if(part=="pictures"){
                    LoadNames("aliases.gz",aliases);
                    var game=Engine();
                    var loader=game.GetType("SeaPower.ResourceLoader",true);
                    resourceInstance=AccessTools.Property(loader,"Instance").GetGetMethod(true);
                    source=loader.GetMethod("getNoesisTextureSourceResource",All,null,new[]{typeof(string),typeof(bool),typeof(bool),typeof(bool)},null);if(source==null)throw new MissingMethodException("profile loader");
                    var images=Method(dcm.GetType("DynamicCampaignMod.UI.Kit.UnitImages",true),"Profile",1);
                    var native=typeof(Fixes).GetMethod("NativePicture",All).MakeGenericMethod(images.ReturnType);
                    h.Patch(images,new HarmonyMethod(native){priority=Priority.First+100});
                }else if(part=="korean"){
                    NormalizeTables();
                    var setup=dcm.GetType("DynamicCampaignMod.UI.Start.CareerSetupViewModel",true);
                    foreach(string method in new[]{"ShipRow","AircraftRow"})Hook(h,Method(setup,method,1),null,"RowName");
                    Hook(h,Method(setup,"get_DetailClass",0),null,"ClassTitle");
                    Hook(h,Method(setup,"get_DetailSub",0),null,"Text");
                    Hook(h,Method(setup,"get_DetailText",0),null,"Text");
                }else{
                    var engine=Engine();
                    missionIni=engine.GetType("SeaPower.SceneCreator",true).GetProperty("MissionIni",All).GetGetMethod(true);
                    sceneInstance=AccessTools.Property(missionIni.DeclaringType,"Instance").GetGetMethod(true);
                    hasSection=Method(missionIni.ReturnType,"doesSectionExist",1);
                    var utils=engine.GetType("SeaPower.Utils",true);
                    var method=utils.GetMethods(All).Single(m=>m.Name=="GetInterceptionChance" && m.GetParameters().Length==4 && m.GetParameters()[1].ParameterType.Name=="WeaponBase");
                    Hook(h,method,null,"Roll");
                }
                Note(part+" active");
            }catch(Exception e){try{h.UnpatchSelf();}catch(Exception){}Note(part+" unavailable: "+e.GetBaseException().Message);}
        }
    }
    static readonly Dictionary<string,string> sensorNames=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    static void LoadNames(string resource,Dictionary<string,string> dict){
        using(var stream=typeof(Fixes).Assembly.GetManifestResourceStream(resource))
        using(var gz=new System.IO.Compression.GZipStream(stream,System.IO.Compression.CompressionMode.Decompress))
        using(var reader=new System.IO.StreamReader(gz)){
            string line;while((line=reader.ReadLine())!=null){var fields=line.Split('\t');dict[fields[0]]=fields[1];}
        }
    }
    static void Heading(ref string __0){
        if(__0!=null && __0.IndexOf("[SignatureFamilies]DistinctiveNoise",StringComparison.OrdinalIgnoreCase)>=0)__0="고유 소음";
    }
    static void CandidateTitle(object __instance,ref string __result){
        if(!string.IsNullOrWhiteSpace(__result) && !__result.StartsWith("MISSING TEXT",StringComparison.OrdinalIgnoreCase))return;
        var key=Read(__instance,"ClassRef") as string;var dict=Read(Mod("FleetCatalog"),"titles") as IDictionary;
        if(key!=null && dict!=null && dict.Contains(key))__result=Korean((string)dict[key]);
    }
    static void Signature(string __0,ref string __result){
        if(string.IsNullOrEmpty(__0))return;
        string key=Regex.Replace(__0,@"^(Radar_|Sonar_|ECM_)","",RegexOptions.IgnoreCase),name;
        if((string.IsNullOrWhiteSpace(__result)||string.Equals(__result,key,StringComparison.OrdinalIgnoreCase)||__result.StartsWith("MISSING TEXT",StringComparison.OrdinalIgnoreCase)) && sensorNames.TryGetValue(key,out name))__result=name;
    }
    static MethodInfo resourceInstance,source;
    static readonly Dictionary<string,string> aliases=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    static readonly Dictionary<string,object> photos=new Dictionary<string,object>(StringComparer.OrdinalIgnoreCase);
    static bool NativePicture<T>(string __0,ref T __result) where T:class {
        string raw;object cached;
        if(string.IsNullOrEmpty(__0)||!aliases.TryGetValue(__0,out raw))return true;
        if(!photos.TryGetValue(raw,out cached)){
            var loader=resourceInstance.Invoke(null,null);if(loader==null)return true;
            cached=source.Invoke(loader,new object[]{"ui/profiles/"+raw+".png",true,true,false});
            photos[raw]=cached;
        }
        if(cached==null)return true;__result=(T)cached;return false;
    }
    static string Korean(string input){
        if(string.IsNullOrEmpty(input))return input;
        return input.Replace("Nuclear-powered guided missile cruiser","핵추진 유도탄 순양함").Replace("Reviewed campaign addition","캠페인 추가 함정").Replace("Alaska class급","알래스카급").Replace("Alaska class","알래스카급").Replace("Giuseppe Garibaldi","주세페 가리발디").Replace("Bergamini","베르가미니").Replace("Trieste","트리에스테");
    }
    static void Text(ref string __result){__result=Korean(__result);}
    static string Title(object unit,string original){
        var key=Read(unit,"Unit") as string;
        var dict=Read(Mod("FleetCatalog"),"titles") as IDictionary;
        return Korean(key!=null && dict!=null && dict.Contains(key)?(string)dict[key]:original);
    }
    static void NormalizeTables(){
        foreach(string table in new[]{"titles","labels"}){
            var dict=Read(Mod("FleetCatalog"),table) as Dictionary<string,string>;if(dict==null)continue;
            foreach(string key in dict.Keys.ToArray())dict[key]=Korean(dict[key]);
        }
    }
    static void RowName(object __result){
        if(__result==null)return;
        string before=Read(__result,"DisplayName") as string;
        string after=Title(__result,before);
        if(string.IsNullOrEmpty(before)||before==after || string.IsNullOrEmpty(after))return;
        Write(__result,"DisplayName",after);
        string name=Read(__result,"Name") as string;if(name!=null)Write(__result,"Name",name.Replace(before,after));
    }
    static void ClassTitle(object __instance,ref string __result){__result=Title(Read(__instance,"SelectedClass"),__result);}
    static void Capture(object __instance){
        var eng=Read(__instance,"_engagement");
        var state=Read(Read(__instance,"_sim"),"State");
        if(eng==null || !campaigns.Contains(Read(Read(state,"Definition"),"id") as string))return;
        var rows=intel.GetOrCreateValue(eng);rows.Clear();
        foreach(var row in Items(Read(__instance,"Enemies"))){
            if(!Equals(Read(row,"Name"),"잠수함 추정 접촉"))continue;
            var mover=Read(row,"Mover");var pos=Read(row,"Position");var id=Read(mover,"Id");
            if(pos==null || id==null || Equals(Read(mover,"SideId"),Read(eng,"PlayerSideId")))continue;
            double lat=Convert.ToDouble(Read(pos,"Lat")),lon=Convert.ToDouble(Read(pos,"Lon")),nm=Convert.ToDouble(Read(row,"ZoneNm"));
            if(Math.Abs(lat)<=90 && Math.Abs(lon)<=360 && nm>0 && !double.IsInfinity(nm))
                rows[Convert.ToInt32(id)]=new Ring{Lat=lat,Lon=((lon+540)%360)-180,Nm=Math.Max(12,nm)};
        }
    }
    const string marker="DCM90s482Battle";
    static void WriteMission(object __0,ref string __result){
        var eng=Read(__0,"Engagement"); Dictionary<int,Ring> rows;
        if(eng==null || !intel.TryGetValue(eng,out rows) || string.IsNullOrEmpty(__result))return;
        var ids=Items(Read(__0,"Units")).Where(u=>Equals(Convert.ToString(Read(u,"Kind")),"Submarine") && !Equals(Read(u,"SideId"),Read(eng,"PlayerSideId"))).Select(u=>Convert.ToInt32(Read(u,"GroupId"))).Distinct();
        __result=Zones(__result,ids.Where(rows.ContainsKey).Select(i=>rows[i]));
    }
    public static string Zones(string input,IEnumerable<Ring> rows){
        if(Regex.IsMatch(input,@"(?im)^\[DCM90s482Battle\]\s*$"))return input;
        var text=new StringBuilder(input.TrimEnd('\r','\n')+"\r\n\r\n["+marker+"]\r\nVersion=482\r\n");
        var refs=new StringBuilder();var sections=new StringBuilder();
        int n=0;
        foreach(var r in rows){
            do{n++;}while(Regex.IsMatch(input,@"(?im)^\s*(?:\[(?:DeploymentZone|Zone)"+n+@"\]|(?:DeploymentZone|Zone)"+n+@"\s*=)"));
            string key="DCM90s482Estimate"+n;
            refs.AppendFormat(inv,"Zone{0}={1}\r\n",n,key);
            sections.AppendFormat(inv,"\r\n[{0}]\r\nType=Patrol\r\nShape=Circle\r\nLabel=잠수함 마지막 추정 구역\r\nGeoPoint={1:0.######},{2:0.######}\r\nRadiusNm={3:0.###}\r\nVisibleIn=Mission\r\nColor=Red\r\nBorderColor=Red\r\nBorderWidth=2\r\nFillOpacity=0.12\r\nBorderOpacity=0.9\r\nLockPosition=True\r\n",key,r.Lat,r.Lon,r.Nm);
        }
        if(refs.Length==0)return text.ToString();
        var original=text.ToString();
        foreach(string root in new[]{"Zones","TaskForceModeDeploymentZones","Task Force Mode Deployment Zones"}){
            var section=Regex.Match(original,@"(?im)^\["+Regex.Escape(root)+@"\][^\r\n]*(?:\r?\n|$)");
            if(section.Success){
                // Indexed keys are also enumerated by the game's reader independently of the declared count.
                return original.Insert(section.Index+section.Length,refs.ToString())+sections;
            }
        }
        return original+"\r\n[Zones]\r\n"+refs+sections;
    }
    static object lastIni;static bool enabled;
    public static float GameRoll(float chance){return chance>0 && chance<.25f?.25f:chance;}
    static void Roll(object __0,object __1,ref ValueTuple<float,Dictionary<string,float>> __result){
        if(__0==null || __1==null || GameRoll(__result.Item1)==__result.Item1)return;
        var scene=sceneInstance.Invoke(null,null);var ini=scene==null?null:missionIni.Invoke(scene,null);
        if(!ReferenceEquals(ini,lastIni)){lastIni=ini;enabled=ini!=null && (bool)hasSection.Invoke(ini,new object[]{marker});}
        if(!enabled || !Equals(Convert.ToString(Read(__0,"_type")),"Missile") || !Equals(Convert.ToString(Read(__1,"_type")),"Missile"))return;
        if(!Equals(Convert.ToString(Read(Read(__0,"CurrentTarget"),"_type")),"Vessel"))return;
        __result.Item1=GameRoll(__result.Item1);
    }
    static void Remember(object __instance){sessions.RemoveAll(w=>!w.IsAlive);sessions.Add(new WeakReference(__instance));}
    static object Session(object vm){
        var body=Read(panel,"body") as MethodInfo;if(body==null)return null;
        foreach(var weak in sessions.AsEnumerable().Reverse()){
            var s=weak.Target;if(s==null)continue;
            var ctx=Read(Read(s,"root"),"DataContext");
            if(body.DeclaringType.IsInstanceOfType(ctx) && ReferenceEquals(body.Invoke(ctx,null),vm))return s;
        }
        return null;
    }
    const string go="연구 단계로 이동";
    static void Button(object vm,bool career){
        if(Session(vm)==null)return;
        ((MethodInfo)Read(Mod(career?"CareerUi":"ShopUi"),career?"can":"canOrder")).Invoke(vm,new object[]{true});
        if(career)Write(vm,"OrderText",go);else ((MethodInfo)Read(Mod("ShopUi"),"priceText")).Invoke(vm,new object[]{go});
        Write(vm,"OrderTip","선행 연구부터 확인하고 담당 연구소를 선택합니다.");
    }
    static void CareerButton(object __0,int __3,bool __result){if(__result && __3==1)Button(__0,true);}
    static void ShopButton(object __0,object __1,bool __result){if(__result && __1==null)Button(__0,false);}
    static bool Click(object vm,bool career){
        var ui=Mod(career?"CareerUi":"ShopUi");
        var text=career?Read(vm,"OrderText"):((MethodInfo)Read(ui,"priceText")).Name.Substring(4);
        if(!career)text=Read(vm,(string)text);
        if(!Equals(text,go))return true;

        try{
            var row=((FieldInfo)Read(ui,career?"asked":"fSelected")).GetValue(vm);
            object[] context={vm,row,null,null,null};
            if(!(bool)Call(ui,career?"ResearchOnly":"Match",context))return false;
            var session=Session(vm);if(session==null)return false;
            Call(session,"Enter",null,null);
            var board=Read(Read(session,"model"),"Projects");if(board==null)return false;
            Focus(board,context[2],(string)context[3],(string)context[4]);
            var scroll=Call(Read(session,"pane"),"FindName","DCM482Trees");
            if(scroll!=null)Call(scroll,"ScrollToTop");
        }catch(Exception e){Note("research selection: "+e.GetBaseException().Message);}
        return false;
    }
    static void Focus(object board,object state,string side,string key){
        object[] args={state,side,0};
        var rows=Items(Call(catalog,"Researchable",args));
        var row=rows.FirstOrDefault(r=>Equals(Read(r,"Unit"),key));if(row==null)return;
        var asm=board.GetType().Assembly;var work=asm.GetType("DCM90s.Projects.Work",true);
        var seen=new HashSet<string>();
        while(seen.Add((string)Read(row,"Unit"))){
            var parent=Call(work,"Parent",state,side,row);
            if(parent==null || (bool)Call(work,"Done",state,side,parent))break;
            row=parent;
        }
        var id=(string)Call(board,"Id",row);
        Write(board,"managing",false);Write(board,"kind",string.Empty);Write(board,"labId",string.Empty);
        var familyName=Call(asm.GetType("DCM90s.Projects.Info",true),"Family",row) as string;
        if(!string.IsNullOrEmpty(familyName))((HashSet<string>)Read(board,"collapsed")).Remove(Read(row,"Nation")+" · "+familyName);
        Call(work,"SwitchCard",board,id);Write(board,"page",0);Call(board,"Refresh");
        var trees=(IList)Read(board,"Trees");var unit=Read(row,"Unit");
        Func<object,bool> match=c=>Equals(Read(Read(c,"Data"),"Unit"),unit);
        var family=Items(trees).FirstOrDefault(t=>match(Read(t,"Anchor")) || Items(Read(t,"Children")).Any(match));
        if(family!=null){
            var reordered=(IList)Activator.CreateInstance(trees.GetType());reordered.Add(family);
            foreach(var t in trees)if(!ReferenceEquals(t,family))reordered.Add(t);
            Write(board,"Trees",reordered);
            var notify=Read(board,"PropertyChanged") as Delegate;
            if(notify!=null)notify.DynamicInvoke(board,new System.ComponentModel.PropertyChangedEventArgs("Trees"));
        }else{
            int max;string[] pages=Convert.ToString(Read(board,"PageText")).Split('/');
            if(pages.Length==2 && int.TryParse(pages[1].Trim(),out max))
                for(int i=1;i<max && !Items(Read(board,"Singles")).Any(match);i++){Write(board,"page",i);Call(board,"Refresh");}
        }
    }
}}
