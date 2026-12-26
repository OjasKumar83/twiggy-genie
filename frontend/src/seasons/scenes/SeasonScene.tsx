import type { ComponentType } from 'react';
import { useRef } from 'react';
import { cx } from '../../lib/cx';
import { useSeason } from '../SeasonProvider';
import type { SceneId } from '../types';
import { BlossomScene } from './Blossom';
import { ConfettiOverlay, FireworksScene } from './Fireworks';
import { LeavesScene } from './Leaves';
import { LightsOverlay, LightsScene } from './Lights';
import { MistScene } from './Mist';
import { MoonScene } from './Moon';
import { RainScene } from './Rain';
import styles from './SeasonScene.module.css';
import { SunScene } from './Sun';
import { useSceneMotion } from './useSceneMotion';

const SCENES: Record<SceneId, { Art: ComponentType; Overlay?: ComponentType }> = {
  lights: { Art: LightsScene, Overlay: LightsOverlay },
  fireworks: { Art: FireworksScene, Overlay: ConfettiOverlay },
  mist: { Art: MistScene },
  blossom: { Art: BlossomScene },
  sun: { Art: SunScene },
  rain: { Art: RainScene },
  leaves: { Art: LeavesScene },
  moon: { Art: MoonScene },
};

/** The seasonal picture, plus an optional strip along the top of the panel it sits in. */
export function SeasonScene({ className }: { className?: string }) {
  const { season } = useSeason();
  const ref = useRef<HTMLDivElement>(null);
  const { Art, Overlay } = SCENES[season.scene];
  useSceneMotion(ref, season.id);

  return (
    <div ref={ref} className={styles.layer} aria-hidden key={season.id}>
      {Overlay && (
        <div className={styles.overlay}>
          <Overlay />
        </div>
      )}
      <div className={cx(styles.art, className)}>
        <svg viewBox="0 0 400 320" preserveAspectRatio="xMidYMax meet">
          <Art />
        </svg>
      </div>
    </div>
  );
}
