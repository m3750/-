using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Security.Cryptography;
using System.Text;
using AnchorChain;
using BepInEx.Logging;
using HarmonyLib;

namespace DcmKorean105 {
    [ACPlugin("sonssam.seapower.korean.ui105","DCM Korean 1.0.5 UI","2.2.19",
        new string[]{},new string[]{"dynamiccampaignmod","sonssam.seapower.dcm.korean.local"})]
    public sealed partial class Entry : IAnchorChainMod {
        const BindingFlags All=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly;
        const string HostHash="c6b7b7b112b7547baf9498688c41cdb102aa1008a3d0c2ee8421062ebd4ae30c";
        static readonly ManualLogSource Log=Logger.CreateLogSource("DCM Korean 105");
        static bool initialized;
        static FieldInfo selectedComponent, targetAssembly, captionsReady, ambiguousTarget;
        static readonly Dictionary<string,Asset> assets=new Dictionary<string,Asset>(StringComparer.Ordinal);
        static readonly Dictionary<string,Dictionary<string,string>> reports=new Dictionary<string,Dictionary<string,string>>();
        static readonly Dictionary<string,Campaign> entries=new Dictionary<string,Campaign>(StringComparer.Ordinal);
        static readonly Dictionary<string,string> intel=new Dictionary<string,string>(StringComparer.Ordinal);
        static string edEnglish,edKorean;
        static PropertyInfo file,title,description;
        static FieldInfo responseStatus,responseBytes;
        static readonly Encoding UTF8=new UTF8Encoding(false,true);
        sealed class Campaign {internal string Folder,Title,KoTitle,Brief,KoBrief;}
        sealed class Edit {internal int At,Length;internal byte[] Text;}
        sealed class Asset {internal string Hash;internal List<Edit> Changes=new List<Edit>();}
        static string Digest(byte[] b) {using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
        static string Dec(string b){return UTF8.GetString(Convert.FromBase64String(b));}
        static string Markup(string s){return s.Replace("\r\n","\n").Replace("\n","<LineBreak/>");}
        static void ReadCatalog(){
            using(var reader=new StreamReader(typeof(Entry).Assembly.GetManifestResourceStream("catalog.tsv"),UTF8)){
                Asset current=null;
                for(string line;(line=reader.ReadLine())!=null;){
                    var a=line.Split('\t');
                    switch(a[0]){
                        case "asset": current=new Asset{Hash=a[2]};assets.Add(a[1],current);break;
                        case "edit": current.Changes.Add(new Edit{At=int.Parse(a[1]),Length=int.Parse(a[2]),Text=Convert.FromBase64String(a[3])});break;
                        case "menu": entries.Add(a[1],new Campaign{Folder=a[2],Title=Dec(a[3]),KoTitle=Dec(a[4]),Brief=Markup(Dec(a[5])),KoBrief=Markup(Dec(a[6]))});break;
                        case "editorbrief": edEnglish=Dec(a[1]);edKorean=Dec(a[2]);break;
                        case "intel": intel.Add(Dec(a[1]),Dec(a[2]));break;
                        case "literal":
                            Dictionary<string,string> set;
                            if(!reports.TryGetValue(a[1],out set)){set=new Dictionary<string,string>();reports.Add(a[1],set);}
                            set.Add(Dec(a[2]),Dec(a[3]));break;
                        default: throw new InvalidDataException("Unknown translation row");
                    }
                }
            }
        }
        static byte[] Apply(string name,byte[] original){
            Asset asset;
            if(original==null||!assets.TryGetValue(name,out asset)||Digest(original)!=asset.Hash)return original;
            using(var dest=new MemoryStream(original.Length)){
                int pos=0;
                foreach(var edit in asset.Changes){
                    dest.Write(original,pos,edit.At-pos);
                    dest.Write(edit.Text,0,edit.Text.Length);
                    pos=edit.At+edit.Length;
                }
                dest.Write(original,pos,original.Length-pos);
                return dest.ToArray();
            }
        }
        static string Phrasing(string s){
            return s.Replace("Can't start: ","시작할 수 없음: ").Replace("Coming soon: this campaign can't be played yet.","공개 예정: 아직 플레이할 수 없는 캠페인입니다.")
                .Replace("<LineBreak/><LineBreak/>Your side: NATO and its allies.", "<LineBreak/><LineBreak/>아군 진영: 나토와 우방국.")
                .Replace("<LineBreak/><LineBreak/>Your side: ","<LineBreak/><LineBreak/>플레이어 진영: ")
                .Replace("NATO and its allies","나토 및 우방국").Replace("US / Japan / Australia and allies","미국·일본·호주 및 우방국")
                .Replace("US / Japan / Australia","미국·일본·호주").Replace("Soviet Union / Warsaw Pact","소련·바르샤바 조약기구")
                .Replace("Soviet Union / China","소련·중국").Replace("<LineBreak/><LineBreak/>Dynamic Campaign Mod.","<LineBreak/><LineBreak/>다이나믹 캠페인 모드.");
        }
        static string ProjectTitle(string name,string old,string ko){
            if(name==old)return ko;
            if(name==old+" (unavailable)")return ko+" (사용 불가)";
            if(name==old+" (coming soon)")return ko+" (공개 예정)";
            return name;
        }
        static void LocalizeRow(object mission){
            if(mission==null||!file.DeclaringType.IsInstanceOfType(mission))return;
            var path=((string)file.GetValue(mission,null)??"").Replace('\\','/');
            var leaf=path.Substring(path.LastIndexOf('/')+1);
            var name=(string)title.GetValue(mission,null);
            var body=(string)description.GetValue(mission,null)??"";
            string newName,newBody;
            if(leaf=="campaign_editor.ini"&&(name=="Campaign Editor"||name=="Campaign Editor (unavailable)"||body.Contains(edEnglish))){
                newName=ProjectTitle(name,"Campaign Editor","캠페인 편집기");
                newBody=Phrasing(body.Replace(edEnglish,edKorean));
            }else{
                Campaign c=null;
                if(leaf.EndsWith(".ini",StringComparison.Ordinal))entries.TryGetValue(leaf.Substring(0,leaf.Length-4),out c);
                if(c==null&&leaf=="campaign.json")c=entries.Values.FirstOrDefault(v=>path.EndsWith("/dynamic_campaigns/"+v.Folder+"/campaign.json",StringComparison.Ordinal));
                if(c==null)return;
                newName=ProjectTitle(name,c.Title,c.KoTitle);
                newBody=Phrasing(body.Replace(c.Brief,c.KoBrief));
            }
            if(newName!=name)title.SetValue(mission,newName,null);
            if(newBody!=body)description.SetValue(mission,newBody,null);
        }
        static void Menu(IEnumerable __result){
            if(__result!=null)foreach(object mission in __result)LocalizeRow(mission);
        }
        static string LocalizeXaml(string original,string name){
            if(original==null||name==null||!assets.ContainsKey(name))return original;
            byte[] b=UTF8.GetBytes(original), translated=Apply(name,b);
            return ReferenceEquals(translated,b)?original:UTF8.GetString(translated);
        }
        static IEnumerable<CodeInstruction> Xaml(IEnumerable<CodeInstruction> input){
            foreach(var i in input){
                yield return i;
                if(i.Calls(typeof(TextReader).GetMethod("ReadToEnd",Type.EmptyTypes))){
                    yield return new CodeInstruction(OpCodes.Ldarg_0);
                    yield return new CodeInstruction(OpCodes.Call,typeof(Entry).GetMethod("LocalizeXaml",All));
                }
            }
        }
        static void Intel(ref string __0){
            string translation;
            if(__0!=null&&intel.TryGetValue(__0,out translation))__0=translation;
        }
        static void Status(ref string __result){
            if(__result=="BEHIND")__result="지연";
            else if(__result=="IN CONTACT")__result="적과 접촉 중";
        }
        static void Browser(string __1,bool __2,object __result){
            if(!__2||__result==null||(int)responseStatus.GetValue(__result)!=200)return;
            string name=(__1??"").TrimStart('/');
            if(name=="")name="index.html";
            if(name.EndsWith(".xaml",StringComparison.Ordinal)||!assets.ContainsKey(name))return;
            byte[] old=(byte[])responseBytes.GetValue(__result), updated=Apply(name,old);
            if(!ReferenceEquals(old,updated))responseBytes.SetValue(__result,updated);
        }
        static IEnumerable<CodeInstruction> Report(IEnumerable<CodeInstruction> input,MethodBase __originalMethod){
            var set=reports[__originalMethod.Name];
            foreach(var instruction in input){
                string translated;
                if(instruction.opcode==OpCodes.Ldstr&&set.TryGetValue((string)instruction.operand,out translated)){
                    var copy=new CodeInstruction(instruction);copy.operand=translated;yield return copy;
                }else yield return instruction;
            }
        }
        static void Install(string part,Action<Harmony> action){
            var h=new Harmony("sonssam.korean105."+part);
            try{action(h);Log.LogInfo("K105 READY "+part);}
            catch(Exception ex){try{h.UnpatchSelf();}catch(Exception){} Log.LogWarning("K105 SKIP "+part+" "+ex.ToString());}
        }
        static HarmonyMethod Hook(string method){return new HarmonyMethod(typeof(Entry).GetMethod(method,All));}
        public void TriggerEntryPoint(){
            if(initialized)return;
            var baseMod=AppDomain.CurrentDomain.GetAssemblies().SingleOrDefault(a=>a.GetName().Name=="SONSSAM_DCM_Korean_Local");
            if(baseMod==null||Digest(File.ReadAllBytes(baseMod.Location))!="a11705bd448b64cc3829ac7252fc5e13a72f6b00be124cbd1294e24142f0cff4"){Log.LogInfo("K105 SKIP base translation");return;}
            var overlay=baseMod.GetType("SONSSAM.SeaPower.Korean.Local.KoreanOverlay",true);
            selectedComponent=baseMod.GetType("SONSSAM.SeaPower.Korean.Local.KoreanLocalEntry",true).GetField("component",All);
            targetAssembly=overlay.GetField("target",All); captionsReady=overlay.GetField("bulkStarted",All);
            ambiguousTarget=overlay.GetField("ambiguousTarget",All);
            Install("startup",h=>h.Patch(overlay.GetMethod("TryFutureCaptions",All),postfix:Hook("WhenReady")));
            WhenReady();
        }
        static void WhenReady(){
            if(initialized)return;
            var active=selectedComponent.GetValue(null);
            if(active==null||!(bool)captionsReady.GetValue(active)||(bool)ambiguousTarget.GetValue(active))return;
            var dcm=(Assembly)targetAssembly.GetValue(active);
            if(dcm==null)return;
            initialized=true;
            if(dcm.GetName().Version!=new Version(1,0,5,0)||Digest(File.ReadAllBytes(dcm.Location))!=HostHash){Log.LogInfo("K105 SKIP target");return;}
            ReadCatalog();
            AttachDisplay(dcm);
            Install("menu",h=>{
                var game=Assembly.Load("Seapower-Scripts");
                var t=game.GetType("SeapowerUI.ViewModels.Mission",true);
                file=t.GetProperty("FileName");title=t.GetProperty("Name");description=t.GetProperty("Description");
                if(file==null||title==null||description==null||!title.CanWrite||!description.CanWrite)throw new MissingMemberException("Mission properties");
                var cb=Hook("Menu");cb.after=new[]{"dynamiccampaignmod"};cb.priority=Priority.Last;
                h.Patch(game.GetType("SeapowerUI.ViewModels.CampaignMenuViewModel",true).GetMethod("GetCampaigns",All,null,Type.EmptyTypes,null),postfix:cb);
            });
            Install("views",h=>h.Patch(dcm.GetType("DynamicCampaignMod.UI.Kit.XamlLoader",true).GetMethod("Read",All),transpiler:Hook("Xaml")));
            Install("editor",h=>{
                var response=dcm.GetType("DynamicCampaignMod.Core.Editor.EditorResponse",true);
                responseStatus=response.GetField("Status",All);responseBytes=response.GetField("Bytes",All);
                if(responseStatus==null||responseBytes==null)throw new MissingFieldException("Editor response");
                h.Patch(dcm.GetType("DynamicCampaignMod.Core.Editor.EditorApi",true).GetMethod("StaticFile",All),postfix:Hook("Browser"));
            });
            Install("intel",h=>h.Patch(dcm.GetType("DynamicCampaignMod.Core.Intel.IntelTexts",true).GetMethod("Fill",All),prefix:Hook("Intel")));
            Install("situation",h=>{
                h.Patch(dcm.GetType("DynamicCampaignMod.UI.Strategy.SituationRow",true).GetMethod("get_Status",All),postfix:Hook("Status"));
                var t=dcm.GetType("DynamicCampaignMod.UI.Strategy.AdmiraltyViewModel",true);
                foreach(var name in reports.Keys){
                    MethodBase method=name==".ctor"?(MethodBase)t.GetConstructors(All).Single(c=>!c.IsStatic&&c.GetParameters().Length==4):t.GetMethod(name,All);
                    h.Patch(method,transpiler:Hook("Report"));
                }
            });
        }
    }
}
