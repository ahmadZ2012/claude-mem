// 0 — بطاقة تعريفية
add(7, imgScene('portrait.jpg','port', `
  <div class="kicker el" data-d="0.5">بطاقة تعريفية</div>
  <div class="h1 el" data-d="0.9">إبراهيم ولد سيداتي</div>
  <div class="rule el" data-d="1.3" data-k="line"></div>
  <div class="h2 el gold" data-d="1.6">المفتش العام لوزارة<br>الاقتصاد والمالية</div>
  <div class="p el" data-d="2.5">المشرف على توزيع المكرمة الرئاسية للجالية الموريتانية في السعودية</div>`, '50% 20%'));

// 1 — الخبر
add(8, imgScene('medal.jpg','land', `
  <div class="kicker el" data-d="0.4">الذكرى 66 لعيد الاستقلال</div>
  <div class="h2 el" data-d="0.9">رئيس الجمهورية يوشّح إبراهيم ولد سيداتي</div>
  <div class="h2 el gold" data-d="2.2">بوسام ضابط في نظام الاستحقاق الوطني</div>`, '50% 15%', 1.08));

// 2 — عنوان
add(5, plainScene(`<div class="big el" data-d="0.3" data-k="zoom" style="font-size:150px">من هو؟</div>
  <div class="sub el" data-d="1.4">مسيرة في الإدارة العمومية</div>`), {flash:true});

// 3 — البدايات
add(9, imgScene('nkc_c.jpg','port', `
  <div class="kicker el" data-d="0.3">البدايات</div>
  <div class="h2 el" data-d="0.7">بدأ موظفًا في وزارة الصحة</div>
  <div class="p el" data-d="1.9">وتدرّج في الوظيفة العمومية من أولى درجاتها، دون واسطة أو قفز فوق المراحل.</div>`, '50% 15%'));

// 4 — المسار
add(11, plainScene(`
  <div class="kicker el" data-d="0.2">المسار المهني</div>
  <div class="h2 el" data-d="0.6">خبرة متراكمة في <span class="gold">التسيير الإداري والمالي</span></div>
  <div class="chain">
    <span class="chip el" data-d="1.5" data-k="pop">وزارة الصحة</span><span class="arrow el" data-d="1.8">←</span>
    <span class="chip el" data-d="2.1" data-k="pop">الوظيفة العمومية</span><span class="arrow el" data-d="2.4">←</span>
    <span class="chip el" data-d="2.7" data-k="pop">الشباب والرياضة</span><span class="arrow el" data-d="3.0">←</span>
    <span class="chip el" data-d="3.3" data-k="pop">الاقتصاد</span><span class="arrow el" data-d="3.6">←</span>
    <span class="chip el" data-d="3.9" data-k="pop">الاقتصاد والمالية</span>
  </div>
  <div class="chain" style="margin-top:56px">
    <span class="chip el" data-d="5.1" data-k="pop">رئيس مصلحة</span><span class="arrow el" data-d="5.5">←</span>
    <span class="chip el" data-d="5.9" data-k="pop">مدير الشؤون الإدارية والمالية</span><span class="arrow el" data-d="6.3">←</span>
    <span class="chip on el" data-d="6.7" data-k="pop">مفتش عام</span>
  </div>`));

// 5 — عنوان المهمة
add(5, plainScene(`<div class="big el" data-d="0.3" data-k="zoom" style="font-size:140px">المهمة</div>
  <div class="sub el" data-d="1.4">الإشراف على <span class="gold">المكرمة الرئاسية</span></div>`), {flash:true});

// 6 — التكليف
add(9, imgScene('majlis.jpg','land', `
  <div class="kicker el" data-d="0.3">تكليف 2025</div>
  <div class="h2 el" data-d="0.7">الإشراف على توزيع <span class="gold">المكرمة الرئاسية</span> على الموريتانيين الأكثر احتياجًا في السعودية</div>
  <div class="p el" data-d="2.5">تنقّل بين مكة المكرمة والمدينة المنورة لإحصاء المستفيدين وتسليمهم مستحقاتهم.</div>`));

// 7 — أصل المكرمة
add(10, imgScene('tv2.jpg','land', `
  <div class="kicker el" data-d="0.3">ولد سيداتي:</div>
  <div class="quote el" data-d="0.7">«أقرّ الرئيس الغزواني هذه المكرمة عام 2021، وفاءً لتعهده بعدم ترك الأكثر احتياجًا على قارعة الطريق»</div>`, '35% 0%', 1.55));

// 8 — تحديث اللوائح
add(10, plainScene(`
  <div class="kicker el" data-d="0.2">أول خطوة: تحديث اللوائح</div>
  <div class="h2 el" data-d="0.6">مراجعة اللوائح السابقة واستبعاد من لم يعد يستوفي الشروط</div>
  <div class="steps" style="width:1100px;margin:24px auto 0;text-align:right">
    <div class="step el" data-d="1.8" data-k="slide"><span class="dot">✓</span><div>المتوفَّون</div></div>
    <div class="step el" data-d="2.6" data-k="slide"><span class="dot">✓</span><div>العائدون نهائيًا إلى موريتانيا</div></div>
    <div class="step el" data-d="3.4" data-k="slide"><span class="dot">✓</span><div>من تحسّنت ظروفهم المعيشية</div></div>
  </div>`));

// 9 — إعادة الفائض
add(10, imgScene('hall.jpg','land', `
  <div class="kicker el" data-d="0.3">حصيلة 2025</div>
  <div class="p el" data-d="0.7">بعد استكمال التوزيع على المسجّلين، بقي أكثر من 25 مليون أوقية،</div>
  <div class="h2 el gold" data-d="2.2">أُعيدت كاملة إلى حساب الخزينة العامة</div>
  <div class="p el" data-d="3.4">لعدم صدور تعليمات بصرفها.</div>`, '60% center'));

// 10 — ثقة متجددة
add(9, plainScene(`
  <div class="kicker el" data-d="0.3">ثقة متجددة</div>
  <div class="h2 el" data-d="0.7">بلغ تصرفه رئيس الجمهورية، فأصرّ على حضوره ضمن الموشّحين</div>
  <div class="p el" data-d="2.2">وجُدّد تكليفه بالإشراف على مكرمة 2026</div>`));

// 11 — أرقام 2026
add(12, plainScene(`
  <div class="kicker el" data-d="0.2">مكرمة 2026</div>
  <div class="stats">
    <div class="stat el" data-d="0.8" data-k="pop"><div class="num" data-count="100">100</div><div class="lbl">مليون أوقية<br>مخصصات العام</div></div>
    <div class="stat el" data-d="1.8" data-k="pop"><div class="num" data-count="900" data-pre="~">~900</div><div class="lbl">مستفيد<br>أغلبهم كبار السن</div></div>
    <div class="stat el" data-d="2.8" data-k="pop"><div class="num" data-count="100" data-suf="%">100%</div><div class="lbl">صرف كامل المخصصات<br>دون إعادة فائض</div></div>
  </div>`));

// 12 — الأولويات
add(13, plainScene(`
  <div class="kicker el" data-d="0.2">معايير المستفيدين الجدد</div>
  <div class="h2 el" data-d="0.6">الأولوية حسب درجة الاحتياج</div>
  <div class="steps" style="width:1400px;margin:24px auto 0;text-align:right">
    <div class="step el" data-d="1.4" data-k="slide"><span class="dot">1</span><div>لا معيل لهم ويعانون أمراضًا خطيرة<small>السرطان، الفشل الكلوي، فشل عضلة القلب</small></div></div>
    <div class="step el" data-d="2.6" data-k="slide"><span class="dot">2</span><div>لا معيل لهم ويعانون أمراضًا مزمنة<small>السكري، ارتفاع ضغط الدم</small></div></div>
    <div class="step el" data-d="3.8" data-k="slide"><span class="dot">3</span><div>لا معيل لهم من غير المرضى</div></div>
    <div class="step el" data-d="4.8" data-k="slide"><span class="dot">4</span><div>الحالات الاجتماعية<small>ومنها الأسر التي تعيل الأيتام</small></div></div>
  </div>`));

// 13 — آلية التسجيل
add(9, plainScene(`
  <div class="kicker el" data-d="0.3">آلية التسجيل</div>
  <div class="h2 el" data-d="0.7">ترشيحات المعرّفين أو طلبات مدعومة بشهادة جماعة</div>
  <div class="p el" data-d="2.2">المعرّفون لا يتقاضون أجرًا، ولا تمنحهم صفتهم أي امتياز في الاستفادة.</div>`));

// 14 — الشفافية
add(10, plainScene(`
  <div class="kicker el" data-d="0.3">شفافية التوزيع</div>
  <div class="p el" data-d="0.7">بإشراف مباشر من المفتش العام</div>
  <div class="p el" data-d="1.5">والقنصلية قدّمت دعمًا لوجستيًا فقط</div>
  <div class="p el" data-d="2.3">توزيع علني بحضور أفراد الجالية</div>
  <div class="h2 el gold" data-d="3.2">بلا أي اعتبارات سياسية أو حزبية</div>`));

// 15 — الانطلاق
add(10, imgScene('tv1.jpg','land', `
  <div class="kicker el" data-d="0.3">انطلاق توزيع 2026</div>
  <div class="h2 el" data-d="0.7">انطلق التوزيع مساء الأربعاء، بالتزامن مع مرور رئيس الجمهورية</div>
  <div class="p el" data-d="2.3">بدءًا بالمستفيدين في اللوائح المحدّثة، ثم الحالات الجديدة حتى صرف كامل المبلغ.</div>`, '30% 20%'));

// 16 — خاتمة تعريفية
add(8, plainScene(`
  <div class="h1 el" data-d="0.3">إبراهيم ولد سيداتي</div>
  <div class="rule el" data-d="0.9" data-k="line"></div>
  <div class="h2 el gold" data-d="1.2">المفتش العام لوزارة الاقتصاد والمالية</div>
  <div class="p el" data-d="2.0">المشرف على توزيع المكرمة الرئاسية للجالية الموريتانية في المملكة العربية السعودية</div>`), {end:true});

