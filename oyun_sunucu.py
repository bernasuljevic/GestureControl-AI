"""
El Arcade - el hareketiyle oynanan oyun platformu (sunucu)

Kamera + model bu Python sürecinde çalışır. Tarayıcıdaki oyunlar:
  - /ws            WebSocket: her karede hareket adı, güven, el konumu (JSON)
  - /kamera.mjpg   kutuları çizilmiş kamera önizlemesi
  - /              oyun sayfaları (oyun/ klasörü)

Çalıştırma:
    python oyun_sunucu.py                 # tarayıcı kendiliğinden açılır: http://localhost:8000
    python oyun_sunucu.py --motor yerel   # internet yoksa
    python oyun_sunucu.py --video test.mp4  # kamera yerine video (test için)
"""
import argparse
import asyncio
import json
import threading
import time
import webbrowser
from collections import deque
from pathlib import Path

import cv2
import yaml

from dedektor import dedektor_olustur
from dogruluk import AktifOgrenme, filtrele

PROJE = Path(__file__).resolve().parent
OYUN_KLASORU = PROJE / "oyun"


class SonKare(threading.Thread):
    """Kamerayı ayrı iş parçacığında okur ve yalnızca EN SON kareyi tutar.
    Model yavaş kalırsa eski kareler birikmez (gecikmenin asıl kaynağı buydu)."""

    def __init__(self, kamera, video=False):
        super().__init__(daemon=True)
        self.kamera, self.video = kamera, video
        self.kosul = threading.Condition()
        self.kare, self.sayac, self.calisiyor = None, 0, True

    def run(self):
        while self.calisiyor:
            ok, kare = self.kamera.read()
            if not ok:
                if self.video:
                    self.kamera.set(cv2.CAP_PROP_POS_FRAMES, 0)
                else:
                    time.sleep(0.02)
                continue
            with self.kosul:
                self.kare, self.sayac = kare, self.sayac + 1
                self.kosul.notify_all()
            if self.video:
                time.sleep(1 / 15)

    def yeni(self, son):
        with self.kosul:
            self.kosul.wait_for(lambda: self.sayac != son or not self.calisiyor, timeout=1.0)
            return self.sayac, self.kare


class KameraIsleyici(threading.Thread):
    """Arka planda kamerayı okur, modeli çalıştırır, son durumu ve önizleme karesini saklar."""

    def __init__(self, ayar, dedektor, aktif, kaynak):
        super().__init__(daemon=True)
        self.ayar, self.dedektor, self.aktif, self.kaynak = ayar, dedektor, aktif, kaynak
        self.kilit = threading.Lock()
        self.durum = {"bagli": False, "hata": None}
        self.jpeg = None
        self.sayac = 0
        self.calisiyor = True

    def _kamera_ac(self):
        if isinstance(self.kaynak, str):
            return cv2.VideoCapture(self.kaynak)
        kamera = cv2.VideoCapture(self.kaynak, cv2.CAP_DSHOW)
        if not kamera.isOpened():
            kamera = cv2.VideoCapture(self.kaynak)
        kamera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return kamera

    @staticmethod
    def _kutu(t, w, h):
        """Kullanıcının bakış açısından (aynalanmış) normalize koordinatlar."""
        return {
            "sinif": t.sinif, "guven": round(t.guven, 3),
            "x": round(1 - (t.x1 + t.x2) / 2 / w, 4),  # el merkezi
            "y": round((t.y1 + t.y2) / 2 / h, 4),
            "ust": round(t.y1 / h, 4),                  # kutunun üstü (işaret parmağının ucu)
            "gen": round((t.x2 - t.x1) / w, 4), "yuk": round((t.y2 - t.y1) / h, 4),
        }

    def run(self):
        kamera = self._kamera_ac()
        if not kamera.isOpened():
            with self.kilit:
                self.durum = {"bagli": False, "hata": "Kamera açılamadı"}
            return
        okuyucu = SonKare(kamera, video=isinstance(self.kaynak, str))
        okuyucu.start()
        gecmis = deque(maxlen=2)  # hareket 2 kare aynı kalınca kararlı sayılır
        fps, onceki, son = 0.0, time.time(), 0
        while self.calisiyor:
            son, kare = okuyucu.yeni(son)
            if kare is None:
                continue
            h, w = kare.shape[:2]
            t0 = time.time()
            ham = self.dedektor.tespit(kare)
            islem_ms = (time.time() - t0) * 1000
            gecerli = filtrele(ham, self.ayar, w, h)
            en_iyi = max(gecerli, key=lambda t: t.guven) if gecerli else None
            # Konum takibi için düşük eşik: model emin olmasa da elin NEREDE olduğunu bilmek yeterli
            min_alan = float(self.ayar.get("min_kutu_orani", 0.0)) * w * h
            takip_adaylari = [t for t in ham if t.guven >= 0.3 and (t.x2 - t.x1) * (t.y2 - t.y1) >= min_alan]
            takip = max(takip_adaylari, key=lambda t: t.guven) if takip_adaylari else None
            if self.aktif:
                self.aktif.kontrol_et(kare, ham)
            sinif = en_iyi.sinif if en_iyi else None
            gecmis.append(sinif)
            stabil = sinif if len(gecmis) == gecmis.maxlen and len(set(gecmis)) == 1 else None

            simdi = time.time()
            fps = 0.9 * fps + 0.1 * (1.0 / max(simdi - onceki, 1e-6))
            onceki = simdi
            durum = {
                "bagli": True, "hata": None, "zaman": simdi, "fps": round(fps, 1), "islem_ms": round(islem_ms),
                "motor": self.dedektor.ad, "sinif": sinif, "stabil": stabil,
                "guven": round(en_iyi.guven, 3) if en_iyi else 0.0,
                "el": self._kutu(en_iyi, w, h) if en_iyi else None,
                "takip": self._kutu(takip, w, h) if takip else None,
                "kutular": [self._kutu(t, w, h) for t in gecerli],
                "aktif_sayac": self.aktif.sayac if self.aktif else 0,
            }

            # Önizleme: aynalanmış, kutulu, küçük JPEG
            onizleme = cv2.flip(kare, 1)
            for t in gecerli:
                x1, x2 = w - t.x2, w - t.x1
                renk = (80, 220, 80) if t is en_iyi else (160, 160, 160)
                cv2.rectangle(onizleme, (x1, t.y1), (x2, t.y2), renk, 3)
                cv2.putText(onizleme, f"{t.sinif} {t.guven:.2f}", (x1, max(18, t.y1 - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
            onizleme = cv2.resize(onizleme, (320, int(320 * h / w)))
            ok, buf = cv2.imencode(".jpg", onizleme, [cv2.IMWRITE_JPEG_QUALITY, 70])
            with self.kilit:
                self.durum = durum
                if ok:
                    self.jpeg = buf.tobytes()
                self.sayac += 1
        okuyucu.calisiyor = False
        kamera.release()

    def anlik(self):
        with self.kilit:
            return self.sayac, self.durum, self.jpeg


def uygulama_olustur(isleyici: KameraIsleyici):
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect
    from fastapi.responses import StreamingResponse
    from fastapi.staticfiles import StaticFiles

    app = FastAPI(title="El Arcade")

    @app.websocket("/ws")
    async def ws(websocket: WebSocket):
        await websocket.accept()
        son = -1
        try:
            while True:
                sayac, durum, _ = isleyici.anlik()
                if sayac != son:
                    son = sayac
                    await websocket.send_text(json.dumps(durum))
                elif not durum.get("bagli"):
                    await websocket.send_text(json.dumps(durum))
                    await asyncio.sleep(1.0)
                await asyncio.sleep(0.01)
        except (WebSocketDisconnect, RuntimeError):
            pass

    @app.get("/kamera.mjpg")
    async def kamera():
        async def akis():
            son = -1
            while True:
                sayac, _, jpeg = isleyici.anlik()
                if jpeg is not None and sayac != son:
                    son = sayac
                    yield b"--kare\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
                await asyncio.sleep(0.04)
        return StreamingResponse(akis(), media_type="multipart/x-mixed-replace; boundary=kare")

    @app.get("/durum")
    async def durum():
        return isleyici.anlik()[1]

    app.mount("/", StaticFiles(directory=str(OYUN_KLASORU), html=True), name="oyun")
    return app


def main():
    ap = argparse.ArgumentParser(description="El Arcade oyun sunucusu")
    ap.add_argument("--motor", choices=["roboflow", "yerel"])
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--video", help="Kamera yerine video dosyası (test için)")
    ap.add_argument("--tarayici_acma", action="store_true", help="Tarayıcıyı otomatik açma")
    args = ap.parse_args()

    ayar = yaml.safe_load(open(PROJE / "config.yaml", encoding="utf-8"))
    if args.motor:
        ayar["motor"] = args.motor
    aktif = AktifOgrenme(ayar, PROJE)
    alt = min([float(ayar["guven_esigi"])] + [float(v) for v in (ayar.get("sinif_esikleri") or {}).values()]
              + ([aktif.alt_esik] if aktif.acik else []))
    dedektor = dedektor_olustur(ayar, PROJE, esik=alt)
    print(f"Tespit motoru: {dedektor.ad}")

    isleyici = KameraIsleyici(ayar, dedektor, aktif, args.video or ayar["kamera"])
    isleyici.start()
    adres = f"http://localhost:{args.port}"
    print(f"\nEl Arcade hazır: {adres}\nKapatmak için bu pencerede Ctrl+C\n")
    if not args.tarayici_acma:
        threading.Timer(1.5, lambda: webbrowser.open(adres)).start()

    import uvicorn
    uvicorn.run(uygulama_olustur(isleyici), host="127.0.0.1", port=args.port, log_level="warning")
    isleyici.calisiyor = False


if __name__ == "__main__":
    main()
