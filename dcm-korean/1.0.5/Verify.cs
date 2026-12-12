using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using HarmonyLib;
partial class Verify {
    sealed class Listener:BepInEx.Logging.ILogListener{
        public void LogEvent(object src,BepInEx.Logging.LogEventArgs ev){Console.WriteLine(ev.Source.SourceName+" "+ev.Data);}
        public void Dispose(){}
    }
    const BindingFlags A=(BindingFlags)60;
    static void Check(bool yes,string note){if(!yes)throw new Exception(note); Console.WriteLine("PASS "+note);}
    static bool SkipNativeBrush() { return false; }
    static void Main(string[] args){
        var noesis = Assembly.Load("Noesis.NoesisGUI");
        var ctor = noesis.GetType("Noesis.SolidColorBrush").GetConstructor(new[]{noesis.GetType("Noesis.Color")});
        new Harmony("test.headless.brush").Patch(ctor, prefix:new HarmonyMethod(typeof(Verify).GetMethod("SkipNativeBrush",A)));
        BepInEx.Logging.Logger.Listeners.Add(new Listener());
        var stock=Assembly.LoadFrom(Path.GetFullPath(args[0]));
        var basis=Assembly.LoadFrom(Path.GetFullPath(args[5]));
        var dll=Assembly.LoadFrom(Path.GetFullPath(args[1]));
        var plugin=dll.GetType("DcmKorean105.Entry");
        plugin.GetMethod("TriggerEntryPoint").Invoke(Activator.CreateInstance(plugin),null);
        var baseEntry=basis.GetType("SONSSAM.SeaPower.Korean.Local.KoreanLocalEntry");
        var overlay=basis.GetType("SONSSAM.SeaPower.Korean.Local.KoreanOverlay");
        Check(!(bool)plugin.GetField("initialized",A).GetValue(null),"inactive base stays off");
        var active=FormatterServices.GetUninitializedObject(overlay);
        baseEntry.GetField("component",A).SetValue(null,active);
        overlay.GetField("target",A).SetValue(active,stock);
        if(args.Contains("--muse")){
            var hostMenu=Assembly.Load("Seapower-Scripts").GetType("SeapowerUI.ViewModels.CampaignMenuViewModel").GetMethod("GetCampaigns",A);
            new Harmony("dynamiccampaignmod").Patch(hostMenu,postfix:new HarmonyMethod(stock.GetType("DynamicCampaignMod.Game.Patches.CampaignMenuPatch").GetMethod("Postfix",A)));
            overlay.GetField("harmony",A).SetValue(active,new Harmony("test.muse.base"));
            var route=overlay.GetField("route",A);
            route.SetValue(active,Enum.ToObject(route.FieldType,2));
            overlay.GetField("installedHooks",A).SetValue(active,Activator.CreateInstance(overlay.GetField("installedHooks",A).FieldType));
            overlay.GetField("Logger",A).SetValue(active,BepInEx.Logging.Logger.CreateLogSource("Muse joint test"));
        } else overlay.GetField("bulkStarted",A).SetValue(active,true);
        overlay.GetMethod("TryFutureCaptions",A).Invoke(active,null);
        if(args.Contains("--muse")) Check((bool)overlay.GetField("bulkStarted",A).GetValue(active),"Muse startup observed original menu and activated its captions");
        if(stock.GetName().Version!=new Version(1,0,5,0)){
            var reader=stock.GetType("DynamicCampaignMod.UI.Kit.XamlLoader").GetMethod("Read",A);
            Check(Harmony.GetPatchInfo(reader)==null,"old DCM keeps existing translation");
            return;
        }
        VerifyDisplay(stock,plugin,args);
        var game=Assembly.Load("Seapower-Scripts");
        var menu=game.GetType("SeapowerUI.ViewModels.CampaignMenuViewModel").GetMethod("GetCampaigns",A);
        var read=stock.GetType("DynamicCampaignMod.UI.Kit.XamlLoader").GetMethod("Read",A);
        var serve=stock.GetType("DynamicCampaignMod.Core.Editor.EditorApi").GetMethod("StaticFile",A);
        var adm=stock.GetType("DynamicCampaignMod.UI.Strategy.AdmiraltyViewModel");
        foreach(var pair in new[]{Tuple.Create("menu",(MethodBase)menu),Tuple.Create("views",(MethodBase)read),Tuple.Create("editor",(MethodBase)serve),Tuple.Create("situation",(MethodBase)adm.GetMethod("BuildSituationHeader",A))}){
            var info=Harmony.GetPatchInfo(pair.Item2);
            Check(info!=null&&info.Owners.Contains("sonssam.korean105."+pair.Item1),"hook "+pair.Item1);
        }
        var intelFill=stock.GetType("DynamicCampaignMod.Core.Intel.IntelTexts").GetMethod("Fill",A);
        var slot=new System.Text.RegularExpressions.Regex(@"\{(\w+)\}");
        foreach(var row in File.ReadAllLines(args[4]).Where(l=>l.StartsWith("intel\t"))){
            var parts=row.Split('\t');string src=D(parts[1]), ko=D(parts[2]);
            var tokens=slot.Matches(src).Cast<System.Text.RegularExpressions.Match>().Select(m=>new ValueTuple<string,string>(m.Groups[1].Value,"VALUE")).ToArray();
            var result=(string)intelFill.Invoke(null,new object[]{src,tokens});
            if(result!=slot.Replace(ko,"VALUE"))throw new Exception("intel "+result);
        }
        Check((string)intelFill.Invoke(null,new object[]{"custom {port}",new[]{new ValueTuple<string,string>("port","X")}})=="custom X","all 46 intel templates + custom template");
        string view=(string)read.Invoke(null,new object[]{"SituationTab.xaml"});
        Check(view.Contains("현재 임무와 그 이유")&&view.Contains("예하 부대")&&view.Contains("{Binding"),"stock SituationTab labels and bindings");
        File.WriteAllText(args[3]+"/SituationTab.xaml",view);
        foreach(string path in new[]{"/","/index.html","/app.js","/panels/bases.js","/panels/forces.js","/editor.css","/absent.js"}){
            object response=serve.Invoke(null,new object[]{args[2],path,true});
            var type=response.GetType();
            int code=(int)type.GetField("Status").GetValue(response);
            byte[] bytes=(byte[])type.GetField("Bytes").GetValue(response);
            if(path=="/absent.js"){Check(code==404,"missing asset keeps status");continue;}
            Check(code==200,"native editor "+path);
            string s=Encoding.UTF8.GetString(bytes);
            if(path=="/"||path=="/index.html")Check(s.Contains("캠페인 편집기")&&s.Contains("app.js"),"localized editor HTML with native module");
            if(path=="/app.js"){Check(s.Contains("내 사본으로 저장")&&s.Contains("기동부대, 잠수함, 비행대"),"localized editor JS");File.WriteAllBytes(args[3]+"/app.mjs",bytes);}
            if(path.StartsWith("/panels/"))Check(s.Contains("이름")&&s.Contains("진영"),"editor panel labels");
            if(path=="/editor.css")Check(bytes.SequenceEqual(File.ReadAllBytes(args[2]+path)),"CSS untouched");
            var headers=(IDictionary)type.GetField("Headers").GetValue(response);
            Check(headers.Contains("Content-Security-Policy"),"original editor headers");
        }
        var project=plugin.GetMethod("Apply",A);
        int viewCount=0,panelCount=0;
        foreach(var line in File.ReadAllLines(args[4]).Where(l=>l.StartsWith("asset\t"))){
            string asset=line.Split('\t')[1];
            if(asset.EndsWith(".xaml")){
                using(var reader=new StreamReader(stock.GetManifestResourceStream(asset))){
                    byte[] orig=Encoding.UTF8.GetBytes(reader.ReadToEnd());
                    var expected=(byte[])project.Invoke(null,new object[]{asset,orig});
                    var actual=(string)read.Invoke(null,new object[]{asset});
                    Check(!expected.SequenceEqual(orig)&&actual==Encoding.UTF8.GetString(expected),"view "+asset);
                    viewCount++;
                }
            }else if(asset.StartsWith("panels/")){
                object response=serve.Invoke(null,new object[]{args[2],"/"+asset,true});
                var bytes=(byte[])response.GetType().GetField("Bytes").GetValue(response);
                Check(!bytes.SequenceEqual(File.ReadAllBytes(Path.Combine(args[2],asset))),"panel "+asset);
                File.WriteAllBytes(Path.Combine(args[3],Path.GetFileNameWithoutExtension(asset)+".mjs"),bytes);panelCount++;
            }
        }
        Check(viewCount==53&&panelCount>=10,"all supported pages and panels");
        var t=game.GetType("SeapowerUI.ViewModels.Mission");
        var file=t.GetProperty("FileName");var name=t.GetProperty("Name");var desc=t.GetProperty("Description");var cmd=t.GetProperty("PlayCommand");
        var nativeRows=new ArrayList();
        string[][] rows=File.ReadAllLines(args[4]).Where(l=>l.StartsWith("menu\t")).Select(l=>l.Split('\t')).ToArray();
        foreach(var row in rows){
            var obj=FormatterServices.GetUninitializedObject(t);
            file.SetValue(obj,"DynamicCampaignMod/menu/"+row[1]+".ini",null);
            name.SetValue(obj,D(row[3]),null);desc.SetValue(obj,D(row[5]).Replace("\n","<LineBreak/>")+"<LineBreak/><LineBreak/>Your side: NATO.<LineBreak/><LineBreak/>Dynamic Campaign Mod.",null);
            nativeRows.Add(obj);
        }
        var editor=FormatterServices.GetUninitializedObject(t);
        file.SetValue(editor,"campaign_editor.ini",null);name.SetValue(editor,"Campaign Editor",null);
        var brief=File.ReadAllLines(args[4]).Single(l=>l.StartsWith("editorbrief\t")).Split('\t');
        desc.SetValue(editor,D(brief[1])+"<LineBreak/><LineBreak/>Dynamic Campaign Mod.",null);
        nativeRows.Add(editor);
        var custom=FormatterServices.GetUninitializedObject(t);
        file.SetValue(custom,"mine.other.ini",null);name.SetValue(custom,"Campaign Editor",null);desc.SetValue(custom,"Personal text",null);nativeRows.Add(custom);
        var cb=plugin.GetMethod("Menu",A);
        for(int rep=0;rep<2;rep++)cb.Invoke(null,new object[]{nativeRows});
        for(int i=0;i<rows.Length;i++){
            var x=nativeRows[i];var row=rows[i];
            Check((string)name.GetValue(x,null)==D(row[4])&&((string)desc.GetValue(x,null)).StartsWith(D(row[6]).Replace("\n","<LineBreak/>"))&&((string)desc.GetValue(x,null)).Contains("플레이어 진영"),row[1]+" title + whole briefing");
            Check(((string)file.GetValue(x,null)).EndsWith(row[1]+".ini")&&cmd.GetValue(x,null)==null,"mission identity");
        }
        Check((string)name.GetValue(editor,null)=="캠페인 편집기"&&((string)desc.GetValue(editor,null)).Contains("브라우저"),"editor menu");
        Check((string)name.GetValue(custom,null)=="Campaign Editor"&&(string)desc.GetValue(custom,null)=="Personal text","unrelated campaign untouched");
    }
    static string D(string s){return Encoding.UTF8.GetString(Convert.FromBase64String(s));}
}
