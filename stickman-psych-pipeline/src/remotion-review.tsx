import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import script from '../workspace/script.json';
import manifest from '../workspace/voice_manifest.json';

const navy = '#1D3557';
const coral = '#E63946';
const paper = '#F5F7FA';

export const RemotionReview: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const currentSeconds = frame / fps;
  const timedScenes = manifest.scenes as Array<{scene_id: number; start_seconds: number; end_seconds: number}>;
  const selected = timedScenes.find((s) => currentSeconds >= s.start_seconds && currentSeconds < s.end_seconds) ?? timedScenes[timedScenes.length - 1];
  const scene = script.scenes.find((s) => s.scene_id === selected?.scene_id) ?? script.scenes[0];
  const entrance = interpolate(frame % Math.max(1, Math.round(fps * 4)), [0, 12], [0.82, 1], {extrapolateRight: 'clamp'});
  const floatY = Math.sin(frame / 18) * 8;

  return (
    <AbsoluteFill style={{background: 'linear-gradient(135deg, #fafbfd, #eaf0f6)', color: navy, fontFamily: 'IBM Plex Sans Arabic, sans-serif'}}>
      <div style={{position: 'absolute', top: 55, right: 110, fontSize: 54, fontWeight: 700}} dir="rtl">قاعدة الدقيقتين لكسر التسويف</div>
      <div style={{position: 'absolute', top: 70, left: 110, padding: '15px 28px', borderRadius: 32, background: 'white', fontSize: 28}} dir="rtl">فكرة نفسية • دليل عملي</div>
      <div style={{position: 'absolute', left: 185, top: 270, width: 620, height: 470, borderRadius: 42, background: 'white', boxShadow: '0 20px 60px #1d35571c', transform: `translateY(${floatY}px) scale(${entrance})`, display: 'grid', placeItems: 'center'}}>
        <svg width="310" height="390" viewBox="0 0 310 390" aria-label="Stick figure">
          <circle cx="155" cy="60" r="45" fill="white" stroke={navy} strokeWidth="12" />
          <path d="M155 110 L155 240 M155 145 L77 202 M155 145 L235 190 M155 240 L90 342 M155 240 L223 342" stroke={navy} strokeWidth="14" strokeLinecap="round" fill="none" />
          <path d="M134 165 L176 165" stroke={coral} strokeWidth="9" strokeLinecap="round" />
        </svg>
      </div>
      <div style={{position: 'absolute', right: 145, top: 240, width: 790, height: 500, borderRadius: 42, background: 'white', boxShadow: '0 20px 60px #1d35571c', display: 'grid', placeItems: 'center'}}>
        <div style={{width: 280, height: 280, borderRadius: 160, border: `14px solid ${coral}`, display: 'grid', placeItems: 'center', fontSize: 76, fontWeight: 700}}>{selected?.scene_id === 3 ? '٢:٠٠' : '✓'}</div>
        <div style={{position: 'absolute', bottom: 25, fontSize: 42, fontWeight: 700}} dir="rtl">{scene?.on_screen_text}</div>
      </div>
      <div style={{position: 'absolute', left: 115, right: 115, bottom: 34, height: 220, borderRadius: 38, background: navy, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '20px 70px', boxSizing: 'border-box', color: 'white', fontSize: 54, fontWeight: 700, textAlign: 'center'}} dir="rtl" lang="ar">{scene?.narration_display}</div>
      <div style={{position: 'absolute', top: 210, right: 150, width: 22, height: 480, borderRadius: 12, background: coral}} />
      <div style={{position: 'absolute', left: 145, bottom: 280, color: paper, fontSize: 1}}>review-only</div>
    </AbsoluteFill>
  );
};
