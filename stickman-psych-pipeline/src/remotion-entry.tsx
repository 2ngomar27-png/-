import React from 'react';
import {Composition, registerRoot} from 'remotion';
import manifest from '../workspace/voice_manifest.json';
import {RemotionReview} from './remotion-review';

const fps = 24;
const durationInFrames = Math.max(1, Math.ceil((manifest.video_duration_seconds as number) * fps));
const Root: React.FC = () => (
  <Composition
    id="ArabicPsychReview"
    component={RemotionReview}
    durationInFrames={durationInFrames}
    fps={fps}
    width={1920}
    height={1080}
  />
);

registerRoot(Root);
