# AQAR Discord Manager

لوحة عربية لإدارة بوتات وسيرفرات Discord، مع استوديو للتصميم وأدوات المجتمع.

## الموقع

- الموقع الرئيسي: https://discord-ai-manager-ar.vercel.app
- رابط النسخة المنشورة التي تم فحصها: https://discord-ai-manager-omar-final.vercel.app
- تسجيل الدخول / الاستوديو: https://discord-ai-manager-omar-final.vercel.app/studio.html
- لوحة التحكم: https://discord-ai-manager-omar-final.vercel.app/admin.html

## الصفحات والملفات

- `src/src/index.html`: الصفحة الرئيسية.
- `src/src/studio.html`: تسجيل الدخول عبر Discord واختيار وضع المستخدم أو الإدارة.
- `src/src/admin.html`: لوحة التحكم الكاملة.
- `src/src/dashboard.html`: مسار توافق للوحة الإدارة القديمة.
- `src/src/premium.css`: تنسيق لوحة التحكم.
- `src/src/assets/discord-hero.webp`: الصورة الرئيسية.
- `src/src/api/interactions.js`: التحقق من توقيع Discord ومعالجة أوامر إنشاء القوالب والتحقق من مالك السيرفر.
- `src/src/api/server-assets.js`: رفع الإيموجي والملصقات إلى السيرفر.
- `src/src/vercel.json`: تحويل الطلبات إلى خدمات Vercel الخلفية.

## المتطلبات

تُضبط مفاتيح Discord وCloudflare وOpenAI في Environment Variables داخل Vercel فقط. لا تحفظ التوكنات أو كلمات المرور داخل ملفات GitHub.

## ملاحظات التشغيل

- `/server-create` ينشئ قنوات وأقساماً ورتباً داخل السيرفر الحالي، ويتطلب أن يكون منفّذ الأمر مالك السيرفر.
- `/server-wipe` يعرض معاينة للعناصر فقط ولا يحذف محتويات السيرفر.
- يجب مزامنة أوامر Slash من لوحة الإدارة بعد تسجيل الدخول إلى Discord.
- توليد الصور يعتمد على إعدادات Cloudflare Workers AI.
- رفع الإيموجي والملصقات يتطلب صلاحية Manage Expressions للبوت.

## النشر

المشروع منشور على Vercel. ملف `vercel.json` يستخدم مجلد الجذر `src` مع الملفات الموجودة تحت `src/src/` في هذا المستودع بسبب مسارات النشر اليدوية المعتمدة في المشروع.
