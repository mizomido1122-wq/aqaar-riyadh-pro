# AQAR Discord Manager

واجهة عربية لإدارة بوت Discord والسيرفرات وأدوات المجتمع.

## الموقع

- الموقع: https://discord-ai-manager-ar.vercel.app
- رابط النسخة الحالية: https://discord-ai-manager-omar-final.vercel.app
- استوديو Discord: https://discord-ai-manager-omar-final.vercel.app/studio.html
- لوحة الإدارة: https://discord-ai-manager-omar-final.vercel.app/admin.html

## أوامر Discord

| الأمر | الوظيفة | الصلاحية |
|---|---|---|
| `/help` | عرض دليل الأوامر | الجميع |
| `/server-info` | إحصائيات السيرفر | الجميع |
| `/member-info` | معلومات العضو ورتبه | الجميع |
| `/poll` | تصويت بخيارين وتفاعلات | إرسال الرسائل |
| `/announce` | إعلان في القناة الحالية | Manage Server |
| `/clear` | حذف 2 إلى 50 رسالة حديثة | Manage Messages |
| `/slowmode` | ضبط الوضع البطيء | Manage Channels |
| `/channel-lock` | قفل أو فتح القناة الحالية | Manage Channels + Manage Roles |
| `/timeout` | مهلة من دقيقة إلى 28 يوماً | Moderate Members |
| `/kick` | طرد عضو | Kick Members |
| `/server-create` | بناء قنوات ورتب من قالب جاهز | مالك السيرفر فقط |
| `/server-wipe` | معاينة العناصر دون حذف | مالك السيرفر فقط |

الأوامر القديمة مثل `/do` و`/template` و`/templates` تبقى محفوظة عند مزامنة الأوامر؛ يتم دمج الأوامر الجديدة مع القائمة الموجودة.

## الحماية

- يتم التحقق من توقيع Discord Ed25519 قبل معالجة أي تفاعل.
- تتم مراجعة صلاحيات منفذ الأمر وصلاحيات البوت قبل أي تعديل.
- لا يسمح أمر `/server-wipe` بالحذف؛ يعرض معاينة فقط.
- أوامر إنشاء القوالب والمسح مخصصة لمالك السيرفر، مع العلم أن Discord قد يُظهر الأمر للمسؤولين بسبب صلاحية Administrator، لكن التنفيذ يظل محمياً بفحص المالك.
- تنظيف الرسائل يتجاوز الرسائل التي مضى عليها أكثر من 14 يوماً لأن Discord لا يسمح بحذفها جماعياً.

## إعدادات النشر

المشروع منشور على Vercel مع مجلد الجذر `src`. أضف مفاتيح Discord وCloudflare وOpenAI في Environment Variables داخل Vercel فقط، ولا تحفظها داخل GitHub.
