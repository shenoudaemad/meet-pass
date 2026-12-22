# meet-pass · التقابل

<div dir="rtl">

**على خط سكة حديد فردي، قطرين جايين في اتجاهين متعاكسين لازم يتقابلوا في محطة فيها حوش، ومكان التقابل بيحدد مين يستنى وقد إيه. الأداة دي بتلاقي الخطة اللي أقل تأخير ممكن، وبتوريك كل قطار وهو بيستنى فين.**

جرّبها في ٣٠ ثانية: <https://shenoudaemad.github.io/meet-pass/>

## الصور · Screenshots

صور من تشغيل الصفحة نفسها، والرسم البياني محسوب بـ`solve()` من أرقام المشروع.

**١. خط الدلتا (عربي): ٦ قطارات، مجموع تأخير ٢٠٥ دقيقة، وأفضل ترتيب من ١٢٠.**

![meet-pass running, Delta line, Arabic UI](assets/meet-pass-live-delta-ar.png)

**٢. خط الصعيد (عربي): ٥ قطارات على ٢٤٠ كم، ١٨٨ دقيقة تأخير، ٦ تقابلات.**

![meet-pass running, Upper Egypt line, Arabic UI](assets/meet-pass-live-upper-ar.png)

**٣. الرسم البياني: أقل تأخير ممكن مقابل عدد القطارات في كل اتجاه.**

![meet-pass chart: best-plan total delay vs trains per direction](assets/meet-pass-chart.png)

## المشكلة

معظم خطوط السكة الحديد مش مزدوجة. القطار اللي رايح والقطار اللي راجع بيمشوا على نفس القضبان، ولازم واحد فيهم يستنى في محطة فيها حوش (loop) لحد ما التاني يعدي. اختيار مكان التقابل بيحدد مين يستنى وقد إيه، والتأخير بيتنقل: قطر واحد واقف بيأخر اللي وراه، واللي وراه بيأخر اللي بعده. الأداة دي بتجرّب ترتيبات الأولوية كلها وبتطلع الخطة اللي مجموع التأخير فيها أقل.

## جرّبها

افتح اللينك فوق، أو نزّل الريبو وافتح `index.html`. مفيش مكتبات ولا مفتاح.

```bash
git clone https://github.com/shenoudaemad/meet-pass
cd meet-pass
python3 model.py      # سيناريو صغير على الطرفية
python3 verify.py     # فحوصات الجدولة
```

## الموديل

- الخط سلسلة محطات، بعضها فيها حوش. المسافة بين حوشين = بلوك، والقطار بيعديه من غير ما يقف.
- أي بلوك بيتشغل بقطار واحد بس، وزمن أمان بين كل قطار والتاني.
- القطار ممنوع يستنى في محطة من غير حوش. ده اللي بيخلي التقابل له مكان محدد.
- التأخير = وقت وصول القطار − وقت وصوله لو كان ماشي لوحده.
- الجدولة: كل مرة بنبعت القطار اللي يقدر يبدأ بدري، حسب ترتيب أولوية، والبحث بيجرّب ٤٠٠ ترتيب. لو القطرات ٥ أو أقل، بنجرّب كل الترتيبات (١٢٠ ترتيب) فالنتيجة هي الأمثل فعلاً.

## أرقام محسوبة

| السيناريو | مجموع التأخير | أكتر قطر |
|---|---|---|
| خط الدلتا، ٣ رايحة و٣ راجعة، فاصل ٦٠ دقيقة | ٢٠٥ دقيقة | ٥٢ دقيقة |
| نفس الخط بفاصل ٦٠ دقيقة، وقطار متأخر ٢٥ دقيقة عن ميعاده | ٢١١ دقيقة | ٧٢ دقيقة |
| خط الصعيد، ٣ رايحة و٢ راجعة، سرعة ٧٠ | ١٨١ دقيقة | ٥٦ دقيقة |
| خط قصير ٦٠ كم، ٤+٤ كل ١٢ دقيقة | ٥٤٩ دقيقة | ١٥٥ دقيقة |
| قطارين بس على خط الدلتا | ٢٠ دقيقة | ٢٠ دقيقة |

آخر سطر هو اللي بيوضح الفكرة: **قطارين بس، وبينهم ساعة، وبرضه في ٢٠ دقيقة تأخير** — لأنهم لازم يتقابلوا، وواحد فيهم لازم يقف. والسطر اللي قبله بيوضح إن خط ٦٠ كم بـ٨ قطرات كل ١٢ دقيقة مش بيستحمل: ٥٤٩ دقيقة تأخير.

## الحدود الصادقة

- **الحوش بيستحمل أي عدد من القطرات المستنية** في الموديل. الحقيقة قطرين.
- **كل القطرات بنفس السرعة.** الخلط بين سريع وبطيء بيغيّر الخطة تمامًا.
- **مفيش إشارات جوه المحطة** ولا زمن صعود ونزول مسافرين.
- **الأمثل مضمون لخمس قطرات أو أقل.** فوق كده دي أفضل خطة لقيناها من ٤٠٠ ترتيب، مش مضمونة تكون الأمثل.
- **مفيش أعطال ولا أسباب تأخير تانية** — كل دقيقة هنا جاية من التقابل.
- **بيانات الخطوط توضيحية.** أسماء المحطات والمسافات قريبة من الواقع بس مش جدول تشغيل رسمي.

## الملفات

| الملف | إيه فيه |
|---|---|
| `index.html` | الواجهة: الخط الزمني، الخطة، التأخير لكل قطر، عربي وإنجليزي |
| `model.js` | الموديل والجدولة والبحث، شغال في المتصفح وفي node |
| `model.py` | نفس الموديل بايثون + سطر أوامر |
| `verify.py` | فحوصات: ١٢٠ خط عشوائي، البحث ضد الحل الشامل، الثبات، الرتابة |

## الرخصة

MIT.

</div>

---

# meet-pass (English)

**On a single-track line, two trains running towards each other have to pass at a station with a loop, and where they meet decides who waits and for how long. This finds the plan with the least total delay and shows every train waiting where it waits.**

Live: <https://shenoudaemad.github.io/meet-pass/>

## The problem

Most railway lines are not double track. The train going one way and the train coming back share the rails, so one of them has to wait at a station with a loop until the other clears. The choice of meeting point decides who waits and for how long, and delay propagates: a stopped train delays the one behind it, which delays the next. This tries every priority order and returns the plan with the smallest total delay.

## Try it

Open the live link, or clone and open `index.html`. No libraries, no key.

```bash
git clone https://github.com/shenoudaemad/meet-pass
cd meet-pass
python3 model.py
python3 verify.py
```

## The model

- The line is a list of stations, some with a loop. The stretch between two loops is a block, and a train runs through a block without stopping.
- One train per block at a time, with a safety headway between trains.
- A train may only wait where there is a loop, which is what fixes where meets can happen.
- Delay = arrival time − the arrival it would have had running alone.
- Scheduling: dispatch whichever train can start soonest, under a priority order; the search tries 400 orders. For five trains or fewer it tries every order (120), so the result is genuinely optimal.

## Worked numbers

| Scenario | Total delay | Worst train |
|---|---|---|
| Delta line, 3 up and 3 down, 60-minute spacing | 205 min | 52 min |
| Same line at 60-minute spacing, one train 25 minutes late | 211 min | 72 min |
| Upper Egypt line, 3 up and 2 down at 70 km/h | 181 min | 56 min |
| Short 60 km line, 4+4 every 12 minutes | 549 min | 155 min |
| Just two trains on the Delta line | 20 min | 20 min |

The last row is the point: **two trains, an hour apart, and still 20 minutes of delay**, because they have to meet somewhere and one of them stops. The row above shows a 60 km line with eight trains every 12 minutes simply does not work: 549 minutes of delay.

## Honest limits

- **Loops hold any number of waiting trains** in the model. A real loop holds two.
- **Every train has the same speed.** Mixing fast and slow trains changes the plan completely.
- **No signals inside a station** and no passenger boarding time.
- **Optimality is guaranteed for five trains or fewer.** Above that it is the best of 400 orders, not proven optimal.
- **No failures or other delay causes** — every minute here comes from meeting the other train.
- **The line data is illustrative.** Station names and distances are close to real but not an official timetable.

## Licence

MIT.
