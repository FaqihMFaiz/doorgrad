import { useEffect, useRef, useState } from "react";
import { SurveyView } from "./components/SurveyView";

const BACKGROUND_VIDEO_SRC =
  "/assets/aistudio/gemini_generated_video_072287a9_69c7d257.mp4";
const DOOR_LEAF_TEXTURE_SRC = "/assets/door-leaf.png";

type ViewStage = "hero" | "opening" | "survey";
type LightPhase = "idle" | "expanding" | "revealing";

export default function App() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const timersRef = useRef<number[]>([]);

  const [stage, setStage] = useState<ViewStage>("hero");
  const [lightPhase, setLightPhase] = useState<LightPhase>("idle");

  const clearTimers = () => {
    timersRef.current.forEach((id) => window.clearTimeout(id));
    timersRef.current = [];
  };

  useEffect(() => {
    const video = videoRef.current;
    if (!video || stage === "survey") return;
    video.muted = true;
    const playPromise = video.play();
    if (playPromise !== undefined) {
      playPromise.catch(() => {
        // Autoplay may be deferred until user interaction in strict browser modes.
      });
    }
  }, [stage]);

  useEffect(() => {
    return () => clearTimers();
  }, []);

  const handleOpenDoor = () => {
    if (stage !== "hero") return;
    clearTimers();
    setStage("opening");
    setLightPhase("expanding");

    // Mount survey once the warm cream veil is completely opaque so there is zero paint hitch
    const mountSurveyTimer = window.setTimeout(() => {
      setStage("survey");

      // Wait ~6 frames after mount so glassmorphism is fully painted before dissolving the veil
      const revealTimer = window.setTimeout(() => {
        setLightPhase("revealing");

        const cleanupTimer = window.setTimeout(() => {
          setLightPhase("idle");
        }, 900);
        timersRef.current.push(cleanupTimer);
      }, 110);

      timersRef.current.push(revealTimer);
    }, 1480);

    timersRef.current.push(mountSurveyTimer);
  };

  const handleReturnToDoor = () => {
    clearTimers();
    setLightPhase("idle");
    setStage("hero");
  };

  const isOpening = stage === "opening";

  return (
    <div className="relative h-full w-full bg-black overflow-hidden">
      {stage !== "survey" && (
        <main className={`hero-stage ${isOpening ? "is-opening" : ""}`}>
          <video
            ref={videoRef}
            className="hero-video"
            src={BACKGROUND_VIDEO_SRC}
            autoPlay
            loop
            muted
            playsInline
            preload="auto"
            aria-hidden="true"
          />
          <div className="hero-scrim" aria-hidden="true" />

          <section className="hero" aria-label="Hero">
            <h1 className="hero-headline">DoorGrad</h1>
            <p className="hero-caption">
              Come inside to predict students&apos; graduate
            </p>
          </section>

          <button
            type="button"
            className={`door-hotspot ${isOpening ? "is-opening" : ""}`}
            onClick={handleOpenDoor}
            aria-label="Open the red door to enter the DoorGrad questionnaire"
          >
            <span className="door-border-glow" aria-hidden="true" />
            <span className="door-aperture" aria-hidden="true">
              <span className="door-portal-light" />
              <img
                src={DOOR_LEAF_TEXTURE_SRC}
                alt=""
                className="door-leaf"
                draggable={false}
              />
            </span>
            <span className="door-hint" aria-hidden="true">
              Click to enter
            </span>
          </button>
        </main>
      )}

      {stage === "survey" && (
        <SurveyView onReturnToDoor={handleReturnToDoor} />
      )}

      {/* Always mounted & pre-composited on GPU so clicking triggers zero texture allocation */}
      <div
        className={`door-transition-layer is-${lightPhase}`}
        aria-hidden="true"
      >
        <div className="door-light-bloom" />
        <div className="door-light-veil" />
      </div>
    </div>
  );
}
