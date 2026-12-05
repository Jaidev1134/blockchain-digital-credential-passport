"use client";
import { useEffect, useState } from "react";
import QRCode from "qrcode";

export default function QrCard({ value, size = 360, filename = "credential-qr.png" }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    let live = true;
    // High-resolution image with whole pixels per module and a 4-module quiet zone, so a
    // downloaded QR (≈1,000 characters, very dense) always decodes. It is shown scaled down to `size`.
    QRCode.toDataURL(value, { errorCorrectionLevel: "L", margin: 4, scale: 10 }).then((u) => live && setSrc(u)).catch(() => {});
    return () => { live = false; };
  }, [value, size]);
  if (!src) return <div className="qr qr-empty" style={{ width: size, height: size }}>Generating QR…</div>;
  return (
    <div className="qr-wrap">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img className="qr" src={src} alt="QR code containing the signed credential" width={size} height={size} />
      <a className="link small" href={src} download={filename}>Download QR image</a>
    </div>
  );
}
