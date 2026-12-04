"""Loopback-only browser controls for live DHAV-1W policy rollouts."""

from __future__ import annotations

import json
import math
import struct
import threading
import time
import zlib
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np


_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>xTerra Policy Teleop</title>
<style>
:root{color-scheme:dark;--bg:#10151d;--panel:#19222d;--line:#2b3a49;--text:#edf4fa;--muted:#9db0c1;--blue:#48b3ff;--orange:#ffb454;--red:#ff626b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,sans-serif}
main{max-width:1180px;margin:auto;padding:20px}h1{font-size:22px;margin:0}p{color:var(--muted);margin:5px 0 18px}
.grid{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(300px,1fr);gap:16px}.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}
#camera{width:100%;aspect-ratio:16/9;background:#080b10;object-fit:contain;border-radius:10px}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px}.stat{background:#111923;padding:9px;border-radius:8px}.stat small{display:block;color:var(--muted)}.stat b{font-variant-numeric:tabular-nums}
.live-log{margin-top:16px;border-top:1px solid var(--line);padding-top:12px}.live-log-title{display:flex;align-items:center;justify-content:space-between;gap:8px}.live-log-title h2{font-size:15px;margin:0}.live-log-count{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}.action-feed{height:250px;overflow-y:auto;display:flex;flex-direction:column;gap:7px;margin-top:9px;padding:8px;background:#111923;border-radius:9px;scrollbar-color:#415365 #111923}.action-entry{border-left:3px solid #617789;background:#19232e;border-radius:6px;padding:7px 9px;font-size:12px}.action-entry.good{border-color:#62d79a}.action-entry.watch{border-color:#ffc266}.action-entry.poor,.action-entry.invalid_state{border-color:#ff626b}.action-entry.unobserved{border-color:#617789}.action-main{display:flex;justify-content:space-between;gap:8px;font-weight:700;font-variant-numeric:tabular-nums}.action-grade.good{color:#8ff0b5}.action-grade.watch{color:#ffd28a}.action-grade.poor,.action-grade.invalid_state{color:#ff9298}.action-components{color:var(--muted);margin-top:3px;font-variant-numeric:tabular-nums}.action-detail{color:#ff9298;margin-top:3px}.action-empty{color:var(--muted);font-size:12px;padding:5px}
.velocity-panel{margin-top:16px;border-top:1px solid var(--line);padding-top:12px}.velocity-panel h2{font-size:15px;margin:0}.velocity-chart{display:block;width:100%;height:220px;margin-top:8px;background:#111923;border-radius:9px}.velocity-legend{display:flex;flex-wrap:wrap;gap:8px 14px;margin-top:8px;color:var(--muted);font-size:11px}.velocity-legend span{display:inline-flex;align-items:center;gap:5px}.velocity-key{width:16px;height:0;border-top:2px solid}.velocity-key.command{border-top-style:dashed}.velocity-key.vx{border-color:#48b3ff}.velocity-key.vx.actual{border-color:#a5ddff}.velocity-key.vy{border-color:#ffb454}.velocity-key.vy.actual{border-color:#ffe0b4}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:12px}.stick-wrap{text-align:center}.stick-wrap h2{font-size:15px;margin:0 0 8px}.stick{width:min(100%,220px);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,#253646,#111923 72%);border:1px solid #415365;touch-action:none;display:block;margin:auto;cursor:crosshair}.stick circle{fill:var(--blue);stroke:#d9f2ff;stroke-width:2}
.label{color:var(--muted);font-size:12px;margin-top:5px}.slider{margin:14px 2px}.slider label{display:flex;justify-content:space-between;margin-bottom:4px}.slider input{width:100%;accent-color:var(--blue)}
button{border:0;border-radius:9px;padding:11px 14px;color:#06101a;background:var(--blue);font-weight:700;cursor:pointer}button.secondary{background:#314456;color:var(--text)}button.stop{background:var(--red);color:#27080b}.buttons{display:flex;gap:9px;margin-top:14px;flex-wrap:wrap}.notice{font-size:12px;color:var(--muted);margin-top:10px}.connection{float:right;color:#a9f1bc}.connection.off{color:var(--orange)}
.settings{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:12px 0}.settings label{display:grid;gap:5px;color:var(--muted);font-size:13px}.settings input,.settings select,.push-value input{width:100%;min-height:40px;border:1px solid #415365;border-radius:8px;background:#111923;color:var(--text);padding:7px 9px;font:inherit}.push-value{display:flex;gap:10px}.push-value label{flex:1;color:var(--muted);font-size:13px}
@media(max-width:800px){.grid{grid-template-columns:1fr}main{padding:12px}.controls{gap:6px}.stick{width:min(42vw,200px)}.settings{grid-template-columns:1fr}}
</style>
</head>
<body><main>
<span class="connection off" id="connection">Connecting…</span>
<h1>xTerra policy teleoperation</h1>
<p>Browser joystick commands go through the loaded policy. Move: forward/back and strafe. Rotate: yaw rate. Keyboard: W/S, A/D, Q/E. Gamepad: left stick and right-stick horizontal.</p>
<div class="grid">
<section class="card">
  <img id="camera" alt="Live MuJoCo view">
  <div class="stats">
    <div class="stat"><small>Simulation time</small><b id="simtime">0.00 s</b></div>
    <div class="stat"><small>Robot + payload COM speed</small><b id="comSpeed">— m/s</b></div>
    <div class="stat"><small>World COM velocity x / y / z (m/s)</small><b id="comVelocity">—</b></div>
  </div>
  <div class="stats">
    <div class="stat"><small>Base vx / vy (m/s) · yaw rate (rad/s)</small><b id="measured">—</b></div>
    <div class="stat"><small>IMU gyro x / y / z (rad/s)</small><b id="imuGyro">—</b></div>
    <div class="stat"><small>IMU specific force x / y / z (m/s²)</small><b id="imuAccel">—</b></div>
  </div>
  <div class="stats">
    <div class="stat"><small>Body roll / pitch / yaw (deg)</small><b id="orientation">—</b></div>
    <div class="stat"><small>Body tilt</small><b id="tilt">0°</b></div>
    <div class="stat"><small>Base height</small><b id="height">—</b></div>
  </div>
  <div class="stats">
    <div class="stat"><small>Command vx / vy (m/s) · yaw (rad/s)</small><b id="command">0, 0, 0</b></div>
    <div class="stat"><small>Command link</small><b id="linkstate">Starting</b></div>
  </div>
  <div class="notice">IMU specific force includes gravity; at rest, Z reads about +9.81 m/s².</div>
  <div class="velocity-panel">
    <h2>Linear velocity · last 10 s</h2>
    <canvas class="velocity-chart" id="velocityChart" aria-label="Commanded and actual COM vx and vy over time"></canvas>
    <div class="velocity-legend">
      <span><i class="velocity-key command vx"></i>Command vx</span><span><i class="velocity-key vx actual"></i>COM vx</span>
      <span><i class="velocity-key command vy"></i>Command vy</span><span><i class="velocity-key vy actual"></i>COM vy</span>
    </div>
    <div class="notice">Command and COM vx/vy are body-frame velocities in m/s.</div>
  </div>
  <div class="live-log">
    <div class="live-log-title"><h2>Live action scores</h2><span class="live-log-count" id="actionCount">0 scored</span></div>
    <div class="notice">Each action is scored after its next policy tick using the same tracking, stability, smoothness and actuator-headroom checks as the session log.</div>
    <div class="action-feed" id="actionFeed" role="log" aria-live="polite"><div class="action-empty">Waiting for the first completed action…</div></div>
  </div>
</section>
<section class="card">
  <div class="controls">
    <div class="stick-wrap"><h2>Move</h2>
      <svg class="stick" id="moveStick" viewBox="0 0 200 200" aria-label="Translation joystick">
        <circle cx="100" cy="100" r="78" fill="none" stroke="#415365" stroke-width="2"/>
        <line x1="100" y1="18" x2="100" y2="182" stroke="#334656"/>
        <line x1="18" y1="100" x2="182" y2="100" stroke="#334656"/>
        <circle id="moveKnob" cx="100" cy="100" r="22"/>
      </svg><div class="label">↑ forward · ↔ strafe</div>
    </div>
    <div class="stick-wrap"><h2>Rotate</h2>
      <svg class="stick" id="yawStick" viewBox="0 0 200 200" aria-label="Yaw joystick">
        <circle cx="100" cy="100" r="78" fill="none" stroke="#415365" stroke-width="2"/>
        <line x1="22" y1="100" x2="178" y2="100" stroke="#334656"/>
        <circle id="yawKnob" cx="100" cy="100" r="22" fill="#ffb454"/>
      </svg><div class="label">left ↺ · ↻ right</div>
    </div>
  </div>
  <div class="slider"><label><span>Maximum linear speed</span><b id="linearValue">5.0 m/s</b></label><input id="linearScale" type="range" min="0" max="5" step="0.1" value="5"></div>
  <div class="slider"><label><span>Yaw speed scale</span><b id="yawValue">100%</b></label><input id="yawScale" type="range" min="0" max="100" value="100"></div>
  <div class="buttons"><button class="secondary" id="zero">Hold zero</button><button class="secondary" id="restart">Restart simulation</button><button class="stop" id="stop">Stop simulation</button></div>
  <div class="notice" id="limits">Reading policy command limits…</div>
  <div class="notice">The final action log and scorecard are written when the session stops. Joystick commands return to zero if the browser link goes quiet.</div>
</section></div>
<div class="grid" style="margin-top:16px">
<section class="card">
  <h2>Terrain and payload</h2>
  <div class="settings">
    <label>Terrain<select id="terrain"></select></label>
    <label>Payload mass (kg)<input id="payloadMass" type="number" min="0" max="20" step="0.5" value="0"></label>
    <label>Payload COM height (m)<input id="payloadComZ" type="number" min="0" max="0.4" step="0.01" value="0.10"></label>
  </div>
  <button id="applyEnvironment">Apply terrain and payload · restart session</button>
  <div class="notice" id="environmentStatus">Terrain or payload changes restart from the initial pose.</div>
</section>
<section class="card">
  <h2>Lateral push</h2>
  <div class="push-value">
    <label>Force (N)<input id="pushForce" type="number" min="1" max="1000" step="10" value="250"></label>
    <label>Duration (s)<input id="pushDuration" type="number" min="0.01" max="2" step="0.01" value="0.10"></label>
  </div>
  <div class="buttons"><button class="secondary" data-push="1">Push left (+Y)</button><button class="secondary" data-push="-1">Push right (−Y)</button></div>
  <div class="notice" id="pushStatus">Pushes act sideways in the robot's body frame and are recorded in session metrics.</div>
</section>
</div></main>
<script>
let bounds={vx:[-0.5,0.5],vy:[-0.5,0.5],wz:[-1,1]},move={x:0,y:0},yaw=0,keys={},gamepad={x:0,y:0,yaw:0},stopped=false,environmentInitialized=false,terrainSignature='',sessionId=null;
const $=id=>document.getElementById(id), moveSvg=$('moveStick'), yawSvg=$('yawStick');
function commandAxis(v,range){return v>=0?v*range[1]:-v*Math.abs(range[0]);}
function drawKnob(svg,id,x,y){const r=78,n=Math.hypot(x,y);if(n>1){x/=n;y/=n;}const k=$(id);k.setAttribute('cx',100+x*r);k.setAttribute('cy',100+y*r);}
function attachStick(svg,which){let active=false;function set(e){const b=svg.getBoundingClientRect(),x=(e.clientX-b.left)/b.width*200,y=(e.clientY-b.top)/b.height*200;let nx=(x-100)/78,ny=(y-100)/78,n=Math.hypot(nx,ny);if(n>1){nx/=n;ny/=n;}if(which==='move'){move={x:nx,y:ny};drawKnob(svg,'moveKnob',nx,ny);}else{yaw=-nx;drawKnob(svg,'yawKnob',nx,0);}}svg.addEventListener('pointerdown',e=>{active=true;svg.setPointerCapture(e.pointerId);set(e);});svg.addEventListener('pointermove',e=>{if(active)set(e);});function release(){active=false;if(which==='move'){move={x:0,y:0};drawKnob(svg,'moveKnob',0,0);}else{yaw=0;drawKnob(svg,'yawKnob',0,0);}}svg.addEventListener('pointerup',release);svg.addEventListener('pointercancel',release);}
attachStick(moveSvg,'move');attachStick(yawSvg,'yaw');
window.addEventListener('keydown',e=>{keys[e.key.toLowerCase()]=true;if(['arrowup','arrowdown','arrowleft','arrowright',' '].includes(e.key.toLowerCase()))e.preventDefault();});window.addEventListener('keyup',e=>keys[e.key.toLowerCase()]=false);window.addEventListener('blur',()=>{keys={};move={x:0,y:0};yaw=0;});
function currentCommand(){let vx=-move.y,vy=-move.x,wz=yaw;vx+=((keys.w||keys.arrowup)?1:0)-((keys.s||keys.arrowdown)?1:0);vy+=((keys.a||keys.arrowleft)?1:0)-((keys.d||keys.arrowright)?1:0);wz+=((keys.q)?1:0)-((keys.e)?1:0);try{const g=navigator.getGamepads&&navigator.getGamepads()[0];if(g){gamepad={x:g.axes[0]||0,y:g.axes[1]||0,yaw:g.axes[2]||0};vx-=gamepad.y;vy-=gamepad.x;wz-=gamepad.yaw;}}catch(_){}const magnitude=Math.hypot(vx,vy);if(magnitude>1){vx/=magnitude;vy/=magnitude;}const maxSpeed=+$('linearScale').value,ym=+$('yawScale').value/100;return{vx:vx*maxSpeed,vy:vy*maxSpeed,wz:commandAxis(Math.max(-1,Math.min(1,wz)),bounds.wz)*ym};}
function fmt(v){return Number.isFinite(v)?v.toFixed(2):'—';}
function fmtVec(v){return Array.isArray(v)?v.map(fmt).join(' / '):'—';}
function drawVelocityChart(rows){const canvas=$('velocityChart'),rect=canvas.getBoundingClientRect();if(!rect.width||!rect.height)return;const dpr=window.devicePixelRatio||1,w=rect.width,h=rect.height;canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);const valid=(rows||[]).filter(r=>Number.isFinite(r.time_s)&&['cmd_vx','cmd_vy','com_vx','com_vy'].every(k=>Number.isFinite(r[k])));if(!valid.length){ctx.fillStyle='#9db0c1';ctx.font='12px system-ui';ctx.fillText('Waiting for velocity samples…',14,24);return;}const latest=valid[valid.length-1].time_s,start=Math.max(valid[0].time_s,latest-10),shown=valid.filter(r=>r.time_s>=start),end=Math.max(latest,start+0.02),left=48,right=10,top=12,bottom=25,pw=w-left-right,ph=h-top-bottom;let maxAbs=Math.max(0.5,...shown.flatMap(r=>[Math.abs(r.cmd_vx),Math.abs(r.cmd_vy),Math.abs(r.com_vx),Math.abs(r.com_vy)]));maxAbs=Math.ceil(maxAbs*2)/2;const x=t=>left+(t-start)/(end-start)*pw,y=v=>top+(maxAbs-v)/(2*maxAbs)*ph;ctx.font='10px system-ui';ctx.textAlign='right';ctx.textBaseline='middle';ctx.strokeStyle='#2b3a49';ctx.lineWidth=1;for(const tick of[-maxAbs,0,maxAbs]){const yy=y(tick);ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(w-right,yy);ctx.stroke();ctx.fillStyle='#9db0c1';ctx.fillText(tick.toFixed(1),left-6,yy);}ctx.textAlign='center';ctx.textBaseline='top';ctx.fillStyle='#9db0c1';for(const f of[0,0.5,1]){const xx=left+f*pw,ago=latest-(start+f*(end-start));ctx.fillText(ago<0.5?'now':`-${ago.toFixed(0)}s`,xx,h-bottom+5);}const series=[['cmd_vx','#48b3ff',[5,4]],['com_vx','#a5ddff',[]],['cmd_vy','#ffb454',[5,4]],['com_vy','#ffe0b4',[]]];for(const[key,color,dash]of series){ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=1.8;ctx.setLineDash(dash);let begun=false;for(const row of shown){const px=x(row.time_s),py=y(row[key]);if(!begun){ctx.moveTo(px,py);begun=true;}else ctx.lineTo(px,py);}ctx.stroke();}ctx.setLineDash([]);}
let actionSessionId=null,lastActionId=0;
function renderActionFeed(s){const feed=$('actionFeed');if(actionSessionId!==s.session_id){actionSessionId=s.session_id;lastActionId=0;feed.replaceChildren();}for(const row of(s.action_judgements||[])){if(row.id<=lastActionId)continue;const empty=feed.querySelector('.action-empty');if(empty)empty.remove();const grade=(row.judgement||'UNOBSERVED').toLowerCase(),entry=document.createElement('div');entry.className='action-entry '+grade;const main=document.createElement('div');main.className='action-main';const title=document.createElement('span');title.textContent=`#${row.policy_step} · ${fmt(row.observed_through_s)} s`;const score=document.createElement('span');score.className='action-grade '+grade;score.textContent=`${row.judgement} · ${fmt(row.action_score_0_100)} / 100`;main.append(title,score);const components=document.createElement('div');components.className='action-components';components.textContent=`Track ${fmt(row.tracking_score_0_100)} · Stable ${fmt(row.stability_score_0_100)} · Smooth ${fmt(row.smoothness_score_0_100)} · Headroom ${fmt(row.actuator_headroom_score_0_100)}`;entry.append(main,components);if(row.safety_event){const detail=document.createElement('div');detail.className='action-detail';detail.textContent=`Safety gate: ${row.safety_event}`;entry.append(detail);}feed.prepend(entry);lastActionId=Math.max(lastActionId,row.id);}while(feed.children.length>60)feed.removeChild(feed.lastChild);if(!feed.children.length){const empty=document.createElement('div');empty.className='action-empty';empty.textContent='Waiting for the first completed action…';feed.append(empty);}$('actionCount').textContent=`${s.action_judgement_count||lastActionId} scored · newest first`;}
async function send(){if(stopped)return;const c=currentCommand();try{await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(c)});}catch(_){} }
async function poll(){try{const r=await fetch('/api/state',{cache:'no-store'});if(!r.ok)throw 0;const s=await r.json();$('connection').textContent='Connected';$('connection').classList.remove('off');$('simtime').textContent=fmt(s.sim_time_s)+' s';$('comSpeed').textContent=fmt(s.com_speed_mps)+' m/s';$('comVelocity').textContent=fmtVec(s.com_velocity_world_mps);$('measured').textContent=[s.vx_mps,s.vy_mps,s.yaw_rate_radps].map(fmt).join(' / ');$('imuGyro').textContent=fmtVec(s.imu_gyro_radps);$('imuAccel').textContent=fmtVec(s.imu_accel_mps2);$('orientation').textContent=fmtVec(s.orientation_rpy_deg);$('command').textContent=[s.command.vx,s.command.vy,s.command.wz].map(fmt).join(' / ');$('tilt').textContent=fmt(s.tilt_deg)+'°';$('height').textContent=fmt(s.base_z_m)+' m';$('linkstate').textContent=s.command_stale?'Timed out → zero':'Live';$('limits').textContent=`Teleop command limits: vx ${s.bounds.vx[0]} to ${s.bounds.vx[1]} m/s · vy ${s.bounds.vy[0]} to ${s.bounds.vy[1]} m/s · yaw ${s.bounds.wz[0]} to ${s.bounds.wz[1]} rad/s`;if(sessionId!==s.session_id){sessionId=s.session_id;environmentInitialized=false;move={x:0,y:0};yaw=0;keys={};drawKnob(moveSvg,'moveKnob',0,0);drawKnob(yawSvg,'yawKnob',0,0);}renderActionFeed(s);drawVelocityChart(s.velocity_history||[]);const signature=JSON.stringify(s.terrain_options);if(signature!==terrainSignature){const selected=$('terrain').value,ids=s.terrain_options.map(o=>o.id);$('terrain').replaceChildren(...s.terrain_options.map(o=>{const el=document.createElement('option');el.value=o.id;el.textContent=o.label;return el;}));$('terrain').value=ids.includes(selected)?selected:s.active_terrain;terrainSignature=signature;}if(!environmentInitialized){$('terrain').value=s.active_terrain;$('payloadMass').value=s.payload_kg;$('payloadComZ').value=s.payload_com_z_m;environmentInitialized=true;}$('applyEnvironment').disabled=!!s.restart_pending;$('restart').disabled=!!s.restart_pending;$('environmentStatus').textContent=s.restart_pending?'Restarting with the selected terrain and payload…':`Active session: ${s.payload_kg} kg payload · ${s.terrain_options.find(o=>o.id===s.active_terrain)?.label||'selected terrain'}.`;}catch(_){$('connection').textContent='Disconnected';$('connection').classList.add('off');}}
$('linearScale').oninput=()=>{$('linearValue').textContent=(+$('linearScale').value).toFixed(1)+' m/s';};$('yawScale').oninput=()=>{$('yawValue').textContent=$('yawScale').value+'%';};
$('applyEnvironment').onclick=async()=>{const mass=+$('payloadMass').value,comz=+$('payloadComZ').value;if(!Number.isFinite(mass)||mass<0||mass>20||!Number.isFinite(comz)||comz<0||comz>0.4){$('environmentStatus').textContent='Mass must be 0–20 kg and COM height 0–0.4 m.';return;}try{const r=await fetch('/api/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({terrain:$('terrain').value,payload_kg:mass,payload_com_z_m:comz})});const result=await r.json();if(!r.ok)throw new Error(result.error||'Could not apply settings');$('environmentStatus').textContent='Restarting with the selected terrain and payload…';$('applyEnvironment').disabled=true;}catch(e){$('environmentStatus').textContent=e.message;}};
$('restart').onclick=async()=>{try{const r=await fetch('/api/restart',{method:'POST'});const result=await r.json();if(!r.ok)throw new Error(result.error||'Could not restart simulation');$('environmentStatus').textContent='Restarting with the current terrain and payload…';$('restart').disabled=true;}catch(e){$('environmentStatus').textContent=e.message;}};
document.querySelectorAll('[data-push]').forEach(button=>button.onclick=async()=>{const force=+$('pushForce').value,duration=+$('pushDuration').value;if(!Number.isFinite(force)||force<1||force>1000||!Number.isFinite(duration)||duration<0.01||duration>2){$('pushStatus').textContent='Force must be 1–1000 N and duration 0.01–2 s.';return;}try{const direction=+button.dataset.push;const r=await fetch('/api/push',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({direction,force_n:force,duration_s:duration})});const result=await r.json();if(!r.ok)throw new Error(result.error||'Could not queue push');$('pushStatus').textContent=`Queued ${force} N ${direction>0?'left (+Y)':'right (−Y)'} for ${duration.toFixed(2)} s.`;}catch(e){$('pushStatus').textContent=e.message;}});
$('zero').onclick=async()=>{move={x:0,y:0};yaw=0;keys={};drawKnob(moveSvg,'moveKnob',0,0);drawKnob(yawSvg,'yawKnob',0,0);await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({vx:0,vy:0,wz:0})});};
$('stop').onclick=async()=>{stopped=true;await fetch('/api/stop',{method:'POST'});$('linkstate').textContent='Stopping…';};
setInterval(send,100);setInterval(poll,250);setInterval(()=>{$('camera').src='/api/frame.png?t='+Date.now();},180);poll();
</script></body></html>"""


def _png_bytes(frame: np.ndarray) -> bytes:
    rgb = np.asarray(frame, dtype=np.uint8)
    if rgb.ndim != 3 or rgb.shape[2] < 3:
        raise ValueError("expected an RGB image")
    rgb = np.ascontiguousarray(rgb[:, :, :3])
    height, width, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[row].tobytes() for row in range(height))

    def chunk(kind: bytes, payload: bytes) -> bytes:
        data = kind + payload
        return struct.pack(">I", len(payload)) + data + struct.pack(">I", zlib.crc32(data) & 0xffffffff)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b"")


class TeleopServer:
    """Threaded HTTP controls bound strictly to IPv4 loopback."""

    def __init__(self, port: int, bounds: dict[str, tuple[float, float]],
                 terrain_options: dict[str, dict], active_terrain: str,
                 payload_kg: float, payload_com_z_m: float,
                 stale_after_s: float = 0.75) -> None:
        self.port = int(port)
        self.bounds = bounds
        self.terrain_options = terrain_options
        self.active_terrain = active_terrain
        self.payload_kg = float(payload_kg)
        self.payload_com_z_m = float(payload_com_z_m)
        self.stale_after_s = float(stale_after_s)
        self._lock = threading.RLock()
        self._command = np.zeros(3, dtype=np.float64)
        self._last_command_at = time.monotonic()
        self._stop_requested = False
        self._restart_request = None
        self._push_requests = []
        self._session_id = 0
        self._frame = None
        self._action_judgements = deque(maxlen=60)
        self._action_judgement_count = 0
        self._velocity_history = deque(maxlen=500)
        self._state = {
            "sim_time_s": 0.0, "vx_mps": 0.0, "vy_mps": 0.0,
            "yaw_rate_radps": 0.0, "tilt_deg": 0.0, "base_z_m": None,
            "com_speed_mps": None, "com_velocity_world_mps": [None] * 3,
            "com_velocity_body_mps": [None] * 3,
            "imu_gyro_radps": [None] * 3, "imu_accel_mps2": [None] * 3,
            "orientation_rpy_deg": [None] * 3,
        }
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def _send(self, status, body, content_type):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def _json(self, status, value):
                self._send(status, json.dumps(value, allow_nan=False).encode(),
                           "application/json; charset=utf-8")

            def do_GET(self):
                if self.path == "/" or self.path.startswith("/?"):
                    self._send(200, _PAGE.encode(), "text/html; charset=utf-8")
                elif self.path.startswith("/api/state"):
                    self._json(200, owner.state())
                elif self.path.startswith("/api/frame.png"):
                    frame = owner.frame()
                    if frame is None:
                        self._send(503, b"frame not ready", "text/plain; charset=utf-8")
                    else:
                        self._send(200, frame, "image/png")
                else:
                    self._send(404, b"not found", "text/plain; charset=utf-8")

            def do_POST(self):
                if self.path == "/api/stop":
                    owner.request_stop()
                    self._json(200, {"ok": True, "stopping": True})
                    return
                if self.path == "/api/restart":
                    try:
                        result = owner.request_restart()
                    except ValueError as exc:
                        self._json(409, {"error": str(exc)})
                        return
                    self._json(200, {"ok": True, **result})
                    return
                if self.path not in ("/api/command", "/api/config", "/api/push"):
                    self._send(404, b"not found", "text/plain; charset=utf-8")
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 4096:
                        raise ValueError("invalid request size")
                    values = json.loads(self.rfile.read(length))
                    if self.path == "/api/command":
                        result = {"ok": True, "command": owner.set_command(values)}
                    elif self.path == "/api/config":
                        result = {"ok": True, **owner.request_configuration(values)}
                    else:
                        result = {"ok": True, **owner.queue_push(values)}
                except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                    self._json(400, {"error": str(exc)})
                    return
                self._json(200, result)

        self._httpd = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
        self._httpd.daemon_threads = True
        self.port = int(self._httpd.server_address[1])
        self._thread = threading.Thread(target=self._httpd.serve_forever,
                                        name="xterra-teleop-http", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def configure_session(self, bounds: dict[str, tuple[float, float]],
                          terrain_options: dict[str, dict], active_terrain: str,
                          payload_kg: float, payload_com_z_m: float) -> None:
        """Reset session state while keeping the browser listener connected."""
        with self._lock:
            self.bounds = bounds
            self.terrain_options = terrain_options
            self.active_terrain = active_terrain
            self.payload_kg = float(payload_kg)
            self.payload_com_z_m = float(payload_com_z_m)
            self._stop_requested = False
            self._restart_request = None
            self._push_requests = []
            self._command[:] = 0.0
            self._last_command_at = time.monotonic()
            self._frame = None
            self._action_judgements.clear()
            self._action_judgement_count = 0
            self._velocity_history.clear()
            self._state = {
                "sim_time_s": 0.0, "vx_mps": 0.0, "vy_mps": 0.0,
                "yaw_rate_radps": 0.0, "tilt_deg": 0.0, "base_z_m": None,
                "com_speed_mps": None, "com_velocity_world_mps": [None] * 3,
                "com_velocity_body_mps": [None] * 3,
                "imu_gyro_radps": [None] * 3, "imu_accel_mps2": [None] * 3,
                "orientation_rpy_deg": [None] * 3,
            }
            self._session_id += 1

    def set_command(self, values: dict) -> dict:
        if not isinstance(values, dict):
            raise ValueError("command must be a JSON object")
        names = ("vx", "vy", "wz")
        command = []
        for name, axis in zip(names, ("vx", "vy", "wz")):
            value = float(values[name])
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            lo, hi = self.bounds[axis]
            command.append(float(np.clip(value, lo, hi)))
        with self._lock:
            if self._stop_requested:
                self._command[:] = 0.0
            else:
                self._command[:] = command
            self._last_command_at = time.monotonic()
            return dict(zip(names, self._command.tolist()))

    def command(self) -> np.ndarray:
        with self._lock:
            if time.monotonic() - self._last_command_at > self.stale_after_s:
                self._command[:] = 0.0
            return self._command.copy()

    def should_stop(self) -> bool:
        with self._lock:
            return self._stop_requested

    def request_stop(self) -> None:
        with self._lock:
            self._stop_requested = True
            self._command[:] = 0.0

    def request_configuration(self, values: dict) -> dict:
        if not isinstance(values, dict):
            raise ValueError("configuration must be a JSON object")
        terrain = str(values["terrain"])
        if terrain not in self.terrain_options:
            raise ValueError("unknown terrain selection")
        payload_kg = float(values["payload_kg"])
        payload_com_z_m = float(values["payload_com_z_m"])
        if not math.isfinite(payload_kg) or not 0.0 <= payload_kg <= 20.0:
            raise ValueError("payload mass must be between 0 and 20 kg")
        if not math.isfinite(payload_com_z_m) or not 0.0 <= payload_com_z_m <= 0.4:
            raise ValueError("payload COM height must be between 0 and 0.4 m")
        with self._lock:
            if self._stop_requested:
                raise ValueError("the session is already stopping")
            option = self.terrain_options[terrain]
            self._restart_request = {
                "terrain": terrain,
                "model": option["path"],
                "payload_kg": payload_kg,
                "payload_com_z_m": payload_com_z_m,
            }
            self._stop_requested = True
            self._command[:] = 0.0
        return {"restarting": True, "terrain": terrain,
                "payload_kg": payload_kg}

    def take_restart_request(self):
        with self._lock:
            request = self._restart_request
            self._restart_request = None
            return request

    def request_restart(self) -> dict:
        with self._lock:
            if self._stop_requested:
                raise ValueError("the session is already stopping")
            active = {
                "terrain": self.active_terrain,
                "payload_kg": self.payload_kg,
                "payload_com_z_m": self.payload_com_z_m,
            }
        return self.request_configuration(active)

    def queue_push(self, values: dict) -> dict:
        if not isinstance(values, dict):
            raise ValueError("push request must be a JSON object")
        direction = float(values["direction"])
        force_n = float(values["force_n"])
        duration_s = float(values["duration_s"])
        if direction not in (-1.0, 1.0):
            raise ValueError("push direction must be -1 or +1")
        if not math.isfinite(force_n) or not 1.0 <= force_n <= 1000.0:
            raise ValueError("push force must be between 1 and 1000 N")
        if not math.isfinite(duration_s) or not 0.01 <= duration_s <= 2.0:
            raise ValueError("push duration must be between 0.01 and 2 seconds")
        with self._lock:
            if self._stop_requested:
                raise ValueError("the session is stopping")
            self._push_requests.append({"direction": int(direction),
                                       "force_n": force_n,
                                       "duration_s": duration_s})
            count = len(self._push_requests)
        return {"queued": True, "pending": count}

    def pop_push_requests(self) -> list[dict]:
        with self._lock:
            requests = self._push_requests
            self._push_requests = []
            return requests

    def update_state(self, *, sim_time_s, body_velocity, angular_velocity,
                     tilt_deg, base_z_m, com_velocity_world=None,
                     com_velocity_body=None, command_velocity=None,
                     imu_gyro=None, imu_accel=None, orientation_rpy_deg=None) -> None:
        values = [float(sim_time_s), float(body_velocity[0]),
                  float(body_velocity[1]), float(angular_velocity[2]),
                  float(tilt_deg), float(base_z_m)]
        values = [v if math.isfinite(v) else None for v in values]

        def finite_vector(vector):
            if vector is None:
                return [None, None, None]
            vector = np.asarray(vector, dtype=np.float64).reshape(-1)
            if vector.size < 3:
                return [None, None, None]
            return [float(v) if math.isfinite(float(v)) else None
                    for v in vector[:3]]

        com_v = finite_vector(com_velocity_world)
        com_v_body = finite_vector(com_velocity_body)
        cmd_v = finite_vector(command_velocity)
        com_speed = (math.sqrt(sum(v * v for v in com_v))
                     if all(v is not None for v in com_v) else None)
        gyro = finite_vector(imu_gyro)
        accel = finite_vector(imu_accel)
        orientation = finite_vector(orientation_rpy_deg)
        with self._lock:
            self._state = {
                "sim_time_s": values[0], "vx_mps": values[1],
                "vy_mps": values[2], "yaw_rate_radps": values[3],
                "tilt_deg": values[4], "base_z_m": values[5],
                "com_speed_mps": com_speed,
                "com_velocity_world_mps": com_v,
                "com_velocity_body_mps": com_v_body,
                "imu_gyro_radps": gyro,
                "imu_accel_mps2": accel,
                "orientation_rpy_deg": orientation,
            }
            if (values[0] is not None and all(v is not None for v in cmd_v[:2])
                    and all(v is not None for v in com_v_body[:2])):
                self._velocity_history.append({
                    "time_s": values[0],
                    "cmd_vx": cmd_v[0], "cmd_vy": cmd_v[1],
                    "com_vx": com_v_body[0], "com_vy": com_v_body[1],
                })

    def publish_action_judgement(self, judgement: dict) -> None:
        """Keep a compact, bounded feed of newly completed policy actions."""
        with self._lock:
            self._action_judgement_count += 1
            self._action_judgements.append({
                "id": self._action_judgement_count,
                "policy_step": int(judgement["policy_step"]),
                "decision_time_s": judgement["decision_time_s"],
                "observed_through_s": judgement["observed_through_s"],
                "judgement": judgement["judgement"],
                "action_score_0_100": judgement["action_score_0_100"],
                "tracking_score_0_100": judgement["tracking_score_0_100"],
                "stability_score_0_100": judgement["stability_score_0_100"],
                "smoothness_score_0_100": judgement["smoothness_score_0_100"],
                "actuator_headroom_score_0_100":
                    judgement["actuator_headroom_score_0_100"],
                "safety_event": judgement["safety_event"],
            })

    def state(self) -> dict:
        command = self.command()
        with self._lock:
            age = max(0.0, time.monotonic() - self._last_command_at)
            return {
                **self._state,
                "command": dict(zip(("vx", "vy", "wz"), command.tolist())),
                "command_stale": age > self.stale_after_s,
                "bounds": {key: list(value) for key, value in self.bounds.items()},
                "stopping": self._stop_requested,
                "restart_pending": self._restart_request is not None,
                "session_id": self._session_id,
                "action_judgements": list(self._action_judgements),
                "action_judgement_count": self._action_judgement_count,
                "velocity_history": list(self._velocity_history),
                "terrain_options": [
                    {"id": key, "label": option["label"]}
                    for key, option in self.terrain_options.items()
                ],
                "active_terrain": self.active_terrain,
                "payload_kg": self.payload_kg,
                "payload_com_z_m": self.payload_com_z_m,
            }

    def publish_frame(self, rgb_frame) -> None:
        encoded = _png_bytes(rgb_frame)
        with self._lock:
            self._frame = encoded

    def frame(self):
        with self._lock:
            return self._frame

    def shutdown(self) -> None:
        self.request_stop()
        self._httpd.shutdown()
        self._httpd.server_close()
