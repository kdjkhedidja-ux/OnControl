# OnControl — مراقبة الموقع والخادم مع إصلاح ذكي

يفحص OnControl بشكل دوري:
- **واجهات API**: كود الاستجابة، زمن الرد، محتوى الرد/مفاتيح JSON.
- **الخدمات على الخادم** (systemd): nginx، mysql، php-fpm، redis…
- **الأدوات المثبتة**: php، node، composer… (هل تعمل؟ ما إصدارها؟)
- **الموارد**: امتلاء القرص، حمل المعالج، الذاكرة المتاحة.
- **شهادة SSL**: كم يوماً بقي قبل انتهائها.

عند حدوث عطل يرسل **إيميل + واتساب** لصاحب الموقع، ثم رسالة "تعافى" عند عودة الخدمة، مع منع تكرار التنبيه نفسه.

## الإصلاح بالذكاء الاصطناعي
يُرسل تفاصيل العطل (وسجلات الخدمة) إلى Claude، فيعيد تشخيصاً بالعربية ويختار إجراء الإصلاح المناسب.

**الأمان:** الذكاء الاصطناعي لا يكتب أوامر بنفسه، بل يختار فقط من قائمة `allowed_actions` التي تحددها أنت في الإعدادات، ويُفرض حد أقصى لعدد الإجراءات في الساعة.

| الوضع | السلوك |
|---|---|
| `off` | معطّل |
| `suggest` | يرسل التشخيص والإجراء المقترح فقط (ابدأ به) |
| `auto` | ينفّذ الإجراء، يعيد الفحص، ويرسل لك النتيجة |

## التثبيت على الخادم (Ubuntu/Debian)
```bash
sudo mkdir -p /opt/oncontrol && sudo cp -r . /opt/oncontrol && cd /opt/oncontrol
sudo python3 -m venv venv && sudo venv/bin/pip install -r requirements.txt
sudo cp config.example.yaml config.yaml      # عدّل الروابط والخدمات والأرقام
sudo cp .env.example .env && sudo chmod 600 .env   # ضع المفاتيح السرية هنا

# تجربة بدون إرسال تنبيهات:
sudo bash -c 'set -a; . ./.env; venv/bin/python -m oncontrol.main --dry-run'

# تشغيل دائم كخدمة:
sudo cp oncontrol.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now oncontrol
journalctl -u oncontrol -f
```
> تحتاج الخدمة صلاحيات root في وضع `auto` لإعادة تشغيل الخدمات.

## إعداد واتساب
- **Meta WhatsApp Cloud API** (الموصى به): أنشئ تطبيقاً في developers.facebook.com، فعّل WhatsApp، وخذ `Phone number ID` و Access Token دائم. ملاحظة: الرسائل خارج نافذة 24 ساعة تتطلب قالب رسالة (template) معتمداً.
- **Twilio**: أسهل للتجربة عبر Sandbox، ضع `provider: twilio`.

## إعداد الإيميل
- SMTP (مثلاً Gmail مع App Password) أو Resend عبر `provider: resend`.

## هيكل المشروع
```
oncontrol/checks.py    # كل أنواع الفحص
oncontrol/notify.py    # الإيميل وواتساب
oncontrol/ai_fixer.py  # التشخيص والإصلاح الآمن
oncontrol/main.py      # الحلقة الدورية وإدارة الحالة
```
