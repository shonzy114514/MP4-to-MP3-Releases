# 1.5.1 localized naming and format hints.
from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
s=p.read_text(encoding="utf-8")
s=s.replace('''                "pick" to listOf("选择 MP4 并转换", "選擇 MP4 並轉換", "Select MP4 and convert", "MP4を選択して変換", "MP4 선택 후 변환", "Choisir MP4 et convertir", "MP4 auswählen und konvertieren", "Elegir MP4 y convertir", "Выбрать MP4 и конвертировать", "Selecionar MP4 e converter"),''','''                "pick" to listOf("选择视频并提取音频", "選擇影片並提取音訊", "Select video and extract audio", "動画を選択して音声を抽出", "동영상 선택 및 오디오 추출", "Choisir une vidéo et extraire l’audio", "Video auswählen und Audio extrahieren", "Seleccionar vídeo y extraer audio", "Выбрать видео и извлечь аудио", "Selecionar vídeo e extrair áudio"),
                "formats" to listOf("支持 MP4、3GP、MKV、WebM、TS 等；具体取决于设备解码能力。", "支援 MP4、3GP、MKV、WebM、TS 等；實際支援取決於裝置解碼能力。", "MP4, 3GP, MKV, WebM and TS; support depends on your device decoders.", "MP4、3GP、MKV、WebM、TS などに対応。端末のデコーダーに依存します。", "MP4, 3GP, MKV, WebM, TS 등을 지원하며 기기 디코더에 따라 달라집니다.", "MP4, 3GP, MKV, WebM et TS ; selon les décodeurs de l’appareil.", "MP4, 3GP, MKV, WebM und TS; abhängig von den Geräte-Decodern.", "MP4, 3GP, MKV, WebM y TS; depende de los decodificadores del dispositivo.", "MP4, 3GP, MKV, WebM и TS; зависит от декодеров устройства.", "MP4, 3GP, MKV, WebM e TS; depende dos descodificadores do dispositivo."),''')
s=s.replace('''        pickButton.text = text("pick")
        resultHeadingLabel.text = text("result")''','''        pickButton.text = text("pick")
        formatsLabel.text = text("formats")
        resultHeadingLabel.text = text("result")''')
s=s.replace("视频音频提取器 1.5.0 · Copyright","视频音频提取器 1.5.1 · Copyright")
s=s.replace("版本 1.5.0 · 可手动检查更新","版本 1.5.1 · 可手动检查更新")
s=s.replace("版本 1.5.0 · 本地转换与智能更新","版本 1.5.1 · 本地转换与智能更新")
if 'formatsLabel.text = text("formats")' not in s or "Select video and extract audio" not in s:
    raise SystemExit("Format labels patch did not apply")
p.write_text(s,encoding="utf-8")
