import { Composition, AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

type Props = { hook: string; colorTheme: string; closingLine: string };

export const MyComposition = () => (
  <Composition id="AdTemplate" component={MyComponent} durationInFrames={60} fps={30} width={540} height={960}
    defaultProps={{ hook: "乾燥肌の人へ", colorTheme: "#1e3a8a", closingLine: "今すぐチェック" }} />
);

export const MyComponent: React.FC<Props> = ({ hook, colorTheme, closingLine }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f, fps });
  const blur = interpolate(f, [0, 12], [12, 0], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: colorTheme, color: "white", justifyContent: "center", alignItems: "center", fontSize: 56 }}>
      <div style={{ transform: `scale(${s})`, filter: `blur(${blur}px)` }}>{hook}</div>
      <div style={{ position: "absolute", bottom: 200, fontSize: 36, opacity: interpolate(f, [30, 45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>{closingLine}</div>
    </AbsoluteFill>
  );
};
