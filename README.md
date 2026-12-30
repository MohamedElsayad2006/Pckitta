# مساعد دليل لوحة تحكم المورد (باكيتة)

## التشغيل محليًا
    pip install -r requirements.txt
    cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # ثم املأ القيم
    streamlit run app.py

## النشر
1. اعمل repo خاص (Private) على GitHub وارفع محتويات المجلد كلها، ومنها مجلد data (ولا ترفع secrets.toml).
2. مفتاح Groq: console.groq.com/keys . مفتاح Gemini (اختياري): aistudio.google.com
3. GitHub token: Settings > Developer settings > Fine-grained tokens، لهذا الـ repo فقط، صلاحية Contents: Read and write.
4. في share.streamlit.io: أنشئ تطبيقًا من الـ repo والملف app.py، والصق القيم في Secrets.
5. من إعدادات المشاركة في التطبيق اجعله متاحًا لمن معه اللينك (الدخول محمي بكلمة المرور).

## ملاحظة
Gemini المجاني قد يستخدم البيانات لتحسين منتجات جوجل. اترك GEMINI_API_KEY فارغًا إن لم ترد ذلك.

## Checklist الاختبار
- [ ] كلمة مرور خاطئة تُرفض، والصحيحة تدخل.
- [ ] "إزاي أضيف منتج جديد؟": الثلاث تبويبات وحقولها، وتنبيه "مسودة"، والصفحات 25-27.
- [ ] الميكروفون: سجّل، النص ينزل في الخانة، عدّله وأرسل.
- [ ] ارفض إذن الميكروفون: الكتابة تعمل.
- [ ] زر النسخ.
- [ ] "إزاي أعمل حملة إعلانية على تيك توك؟": غير مذكور في دليل المستخدم.
- [ ] عدّل اسم زر في نسخة من الدليل وارفعها بالـ PIN: الرد يتغير، ويظهر commit في GitHub.
- [ ] أعد تشغيل التطبيق: الدليل الجديد ما زال موجودًا.
