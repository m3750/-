using System;using System.IO;using Mono.Cecil;
class Resources{static void Main(string[] a){using(var m=ModuleDefinition.ReadModule(a[0])){Console.WriteLine(m.Mvid);foreach(var r in m.Resources){var e=r as EmbeddedResource;if(e==null)continue;var b=e.GetResourceData();Console.WriteLine(e.Name+" "+b.Length);if(a.Length>1)File.WriteAllBytes(Path.Combine(a[1],Path.GetFileName(e.Name)),b);}}}}
