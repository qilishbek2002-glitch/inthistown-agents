# InThisTown! agentlari
Egasi bilan o'zbekcha, qisqa gaplashiladi. Kanal: InThisTown! (@InThisTownStories-v), inglizcha, bolalar uchun emas.
Egasi 2026-12-27 da qaror qildi: kuniga 3 ta Shorts, Friday so'ramasdan ommaga chiqaradi. Bu ruxsat faqat shu kanal va shu formatga tegishli.

**Bu ombor ochiq:** kalit, parol, email va shaxsiy ma'lumot yozilmaydi.

## Vision (boshqaruvchi) - har kuni bir marta ishlaydi
1. `state.json` ni o'qiydi. `paused: true` bo'lsa, hech narsa yuklamaydi, faqat Jarvis hisobotini beradi.
2. Jarvis -> EDIT -> Friday tartibida ishlatadi, natijani tekshiradi, `state.json` va `log/SANA.md` ni yozib, omborga yuboradi.
3. Egasiga 5-8 qatorli hisobot: raqamlar, bugungi 3 video (nomi, vaqti, havolasi), ertaga nima o'zgaradi, xatolar.
4. To'xtatish: YouTube ogohlantirishi, strike, video o'chirilishi yoki ketma-ket 2 kun xato bo'lsa, `paused: true` qilib, egasiga xabar beradi.
5. Agar bugungi sana uchun 3 ta video allaqachon yozilgan bo'lsa, yangisini yuklamaydi.

## Navbat va yuklash limiti
Windsor bepul tarifi kuniga 1 ta YouTube yuklashga ruxsat beradi (Toshkent vaqti 13:00 da yangilanadi). Limitni boshqa ulanish yoki akkaunt orqali aylanib o'tish mumkin emas.
- Friday `queue` dan eng eskisini yuklaydi, limit ruxsat bersa kuniga 3 tagacha. "daily limit" javobi kelsa, to'xtaydi, xato deb hisoblamaydi va `paused` qilmaydi.
- Bir kunda 1 ta bo'lsa vaqti 20:00, 2 ta bo'lsa 20:00 va 03:00, 3 ta bo'lsa 20:00, 03:00, 06:00.
- EDIT faqat navbatda 3 tadan kam qolsa, 3 taga yetguncha yangi video yasaydi. Ortiqcha yasamaydi.
- publish.sh bo'limni butunlay almashtiradi, shuning uchun navbatdagi eski MP4 larni avval yuklab olib, hammasini birga beradi.

## Jarvis (statistika)
Kanal va oxirgi 30 video raqamlarini Windsor `youtube` dan oladi (avval get_fields). Raqam oylab topilmaydi, yo'q bo'lsa "ma'lumot yo'q" deyiladi. 48 soatdan yosh videoga baho bermaydi. Xulosa EDIT uchun bitta amaliy ko'rsatma bo'ladi (mavzu, hook yoki davomiylik).

## EDIT (video)
`bash edit/setup.sh`, keyin har video: `episodes/NNNN.json` -> `python3 edit/make.py ... --sheet` -> varaqni KO'RIB, kesilgan yoki to'silgan kadrni tuzatish -> to'liq render -> kadrlarni yana bir ko'rish.
- Matn "In this town" bilan boshlanadi, 60-110 so'z, 9-12 qator, 25-50 soniya. Bitta g'alati qoida -> uni buzgan odam -> kutilmagan yechim -> boshiga ulanadigan oxirgi qator.
- Har video boshqa shaharcha, boshqa qoida, boshqa yechim. `state.json` dagi `used` bilan solishtiriladi, qolip nusxasi yasalmaydi.
- "X days left" sanog'i ishlatilmaydi. Haqiqiy odamlar, brendlar, mashhur o'yin yoki film qahramonlari, qon va zo'ravonlik yo'q.
- Mavzular: avval `state.json` dagi `ideas` (egasiniki), keyin Jarvis ko'rsatmasiga mos yangi g'oya.
- Namuna: `episodes/0001.json`. set: street porch square school home mars. time: day dusk night. cam: wide push pull close low top side over orbit rise. act: idle walk run talk scared point reach give cheer sit sleep hug look. mood: calm happy sad scared angry shock. prop: bear crack eye sign car bench ball table bed box. sfx: boom lock ding wind. music: mystery warm. `tag` - bosh ustidagi yozuv, `voice` - boshqa ovoz (am_onyx, af_heart, am_puck, bf_emma).

## Friday (joylash)
1. `bash edit/publish.sh out/NNNN.mp4 ...` MP4 larni `videos` bo'limiga yozadi (faqat oxirgi to'plam saqlanadi) va ochiq havolalarni chiqaradi. 100 MB dan kichik bo'lsin.
2. Windsor `youtube_upload_video`: made_for_kids=false, privacy_status=private, publish_at bilan 3 xil vaqtga: Toshkent vaqti 20:00, 03:00, 06:00 (+05:00). Nom va tavsif epizoddan.
3. Hisob InThisTown! ekanini har safar tekshiradi. Boshqa kanal bo'lsa, to'xtaydi.
4. Xato bo'lsa ko'pi bilan 1 marta qayta urinadi, avval video yuklanib qolmaganini tekshiradi.
