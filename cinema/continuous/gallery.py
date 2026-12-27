from finish import home,D,C,OUT
import subprocess,json,html,os
films={
 'lowbeam':('Low Beam','Night drive · wave phonk','A pearl coupe leaves a basement garage, crosses the city at night and parks under the last lights. The wheel and engine timing share a single speed curve.','Two five-minute camera passes of the same road are re-edited over 12 laps. The hour includes a Sound opening, original sequenced music and synthesized road audio.',[(0,'Start'),(65,'Tunnel'),(154,'Bridge'),(369,'Second pass'),(1800,'30:00'),(3540,'59:00')]),
 'rain':('Rain Glass','Thunderstorm · cabin audio','Listen from the following car. Rain gathers on the windshield, the wipers leave trails and thunder follows the lightning. Includes light flashes.','An hour of rendered frames. The route and storm cues recur with changes in speed, position, camera and weather. Generated rain ambience with synthesized tire and wiper layers.',[(8,'First drops'),(26,'Lightning'),(62,'Bridge'),(900,'15:00'),(1800,'30:00'),(3540,'59:00')]),
 'willow':('Willow Run','Stream · continuous flow','Current splits around scanned rocks and carries small bubbles through an uneven channel. Stationary camera views linger for four minutes each.','A continuous hour of simulated flow with 15 camera intervals and no repeated video segments. The layered sound beds recur at different intervals.',[(0,'00:00'),(480,'08:00'),(960,'16:00'),(1920,'32:00'),(2880,'48:00'),(3540,'59:00')]),
 'brook':('Fernwater','Creek · compact edition','A quiet water study with six views from the stream bank, including low angles at the waterline and a close look at submerged pebbles.','Each view uses 24 seconds of rendered current, held through repetitions for two minutes. The hour uses a continuous mix of overlapping generated water sounds.',[(0,'00:00'),(120,'02:00'),(360,'06:00'),(600,'10:00'),(1800,'30:00'),(3540,'59:00')]),
 'vector':('Apex','Car edit · vertical','Headlight details, low rolling shots and bodywork close-ups in portrait framing, cut in four-second groups to a harder 150 BPM groove.','An hour of music over re-edits of 40 seconds of rolling shots. The source angles repeat in changing orders.',[]),
 'contact':('Contact','Atmospheric phonk · still','A rooftop car meet depicted in the style of an early digital flash camera. One still cover stays on screen while the music plays.','Original AI-generated artwork, held intentionally. The music is a Sound single followed by a one-hour set trimmed to fit.',[]),
 'vespera':('Vespera','Brazilian funk · visualizer','Three ink panels follow one fictional rider from the street to the helmet and the road. The side traces pulse in time with the percussion.','An 86.4-second sequence of original generated illustrations and animated light repeats under a one-hour music program. Contains high-contrast cuts.',[]),
 'interstate':('Interstate','Retro drive · synthwave','A long, quiet highway beneath an imagined night sky. The dashboard clock and road lights are the only foreground graphics.','The television-style drive recurs against an original electronic mix.',[]),
 'tape':('Tape Club','Drift · 4:3','A circuit seen through a handheld camcorder. Tire spray and smoke follow the line taken on the pavement.','Independent repeats of a drift session with an hour of music.',[])
}
def link(src,dest):
 if dest.exists() and os.path.samefile(src,dest):return
 if dest.exists():dest.unlink()
 dest.hardlink_to(src)
def render():
 items=[]
 assets=home/'.frames';assets.mkdir(exist_ok=True)
 for key,(title,genre,desc,note,cues) in films.items():
    path=home/(title+' — 1 hour.mp4')
    if not path.exists() or not (OUT/(key+'-frames.jpg')).exists():continue
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams']
    v,a=streams[:2]
    assert min(float(v['duration']),float(a['duration']))>=3599.99
    for suffix in ['.jpg','-frames.jpg']:link(OUT/(key+suffix),assets/(key+suffix))
    data=dict(key=key,name=title,genre=genre,description=desc,note=note,src=path.name,poster='.frames/'+key+'.jpg',grid='.frames/'+key+'-frames.jpg',jumps=cues or [[s,''] for s in range(0,3600,600)])
    data['spec']=f"{v['width']} × {v['height']} · {v['r_frame_rate'].split('/')[0]} fps · {v['codec_name'].upper()} · {path.stat().st_size/1000000:.0f} MB"
    items.append(data)
 output=(D/'Hours.source.html').read_text().replace('__DATA__',json.dumps(items,ensure_ascii=False))
 (home/'Watch.html').write_text(output)
 (home/'Credits.html').write_text((D/'credits.html').read_text())
 print('Published locally:',[d['name'] for d in items])
if __name__=='__main__':render()
