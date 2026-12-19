param([string]$Plan)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
# Minimal stdio clients pass SystemRoot but omit windir used by SAPI voice tokens.
if (-not $env:windir) { $env:windir = $env:SystemRoot }
Add-Type -AssemblyName System.Speech
Add-Type -ReferencedAssemblies System.Speech,System.Xml -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Speech.AudioFormat;
using System.Speech.Synthesis;

public static class TeacherSpeech {
    public static Dictionary<string,long> Render(string voice, int speed, string ssml, string file) {
        var marks = new Dictionary<string,long>();
        using (var synth = new SpeechSynthesizer()) {
            synth.SelectVoice(voice);
            synth.Rate = speed;
            synth.BookmarkReached += (src,e) => marks.Add(e.Bookmark, e.AudioPosition.Ticks);
            synth.SetOutputToWaveFile(file, new SpeechAudioFormatInfo(
                16000, AudioBitsPerSample.Sixteen, AudioChannel.Mono));
            synth.SpeakSsml(ssml);
            synth.SetOutputToNull();
        }
        return marks;
    }
}
'@
$batch = Get-Content -LiteralPath $Plan -Encoding UTF8 -Raw | ConvertFrom-Json
foreach ($item in $batch) {
    $events = [TeacherSpeech]::Render($item.voice,$item.speed,$item.ssml,$item.file)
    ConvertTo-Json -InputObject $events -Compress | Set-Content -LiteralPath ($item.file + '.json') -Encoding UTF8
}
