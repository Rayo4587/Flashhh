import json, subprocess, sys, re, os
for f in sys.argv[1:]:
    r = subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-af','loudnorm=I=-14:TP=-2:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr
    m = json.loads(r[r.rindex('{'):r.rindex('}')+1])
    af = (f"loudnorm=I=-14:TP=-2:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,alimiter=limit=0.82:level=disabled,aresample=48000")
    tmp = f + '.tmp.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-map','0:v','-map','0:a','-c:v','copy','-af',af,'-c:a','aac','-b:a','192k','-movflags','+faststart',tmp],check=True)
    os.replace(tmp, f)
    chk = subprocess.run(['ffmpeg','-nostats','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', chk)[-1]; P = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', chk)[-1]
    print(os.path.basename(f), I, 'LUFS, pico', P, 'dBFS')
