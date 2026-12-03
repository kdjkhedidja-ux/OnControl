// Wording of public status pages, written for the visitors of our customers' sites (not for engineers).
export const STATUS = {
  en: {
    overall: { operational: "All systems operational", partial: "Some services are having problems", major: "Major outage", unknown: "Status not available yet" },
    overallSub: { operational: "Everything is working normally.", partial: "We know about it and are working on it.", major: "We know about it and are working on it.", unknown: "Data will appear after the first checks." },
    state: { operational: "Operational", disruption: "Disruption", unknown: "No data" },
    services: "Services", uptime: "uptime", daysAgo: "{n} days ago", today: "Today", noData: "No data",
    history: "Past incidents", historySub: "Last 14 days", none: "No incidents in the last 14 days.",
    disruption: "{c} disruption", resolved: "Resolved", ongoing: "Ongoing",
    started: "Started", ended: "Resolved", duration: "Duration", updated: "Updated", notFound: "This status page does not exist or is turned off.",
    visit: "Visit site", powered: "Powered by",
  },
  fr: {
    overall: { operational: "Tous les services fonctionnent", partial: "Certains services rencontrent des problèmes", major: "Panne majeure", unknown: "Statut pas encore disponible" },
    overallSub: { operational: "Tout fonctionne normalement.", partial: "Nous sommes au courant et y travaillons.", major: "Nous sommes au courant et y travaillons.", unknown: "Les données apparaîtront après les premières vérifications." },
    state: { operational: "Opérationnel", disruption: "Perturbation", unknown: "Pas de données" },
    services: "Services", uptime: "de disponibilité", daysAgo: "Il y a {n} jours", today: "Aujourd’hui", noData: "Pas de données",
    history: "Incidents passés", historySub: "14 derniers jours", none: "Aucun incident ces 14 derniers jours.",
    disruption: "Perturbation : {c}", resolved: "Résolu", ongoing: "En cours",
    started: "Début", ended: "Résolu", duration: "Durée", updated: "Mis à jour", notFound: "Cette page de statut n’existe pas ou est désactivée.",
    visit: "Voir le site", powered: "Propulsé par",
  },
  ar: {
    overall: { operational: "جميع الخدمات تعمل", partial: "بعض الخدمات تواجه مشاكل", major: "انقطاع كبير", unknown: "الحالة غير متاحة بعد" },
    overallSub: { operational: "كل شيء يعمل بشكل طبيعي.", partial: "نحن على علم بذلك ونعمل على حله.", major: "نحن على علم بذلك ونعمل على حله.", unknown: "ستظهر البيانات بعد أول عمليات الفحص." },
    state: { operational: "يعمل", disruption: "اضطراب", unknown: "لا توجد بيانات" },
    services: "الخدمات", uptime: "نسبة التوفر", daysAgo: "قبل {n} يوماً", today: "اليوم", noData: "لا توجد بيانات",
    history: "الحوادث السابقة", historySub: "آخر 14 يوماً", none: "لا توجد حوادث خلال آخر 14 يوماً.",
    disruption: "اضطراب في {c}", resolved: "تم الحل", ongoing: "جارٍ",
    started: "البداية", ended: "الحل", duration: "المدة", updated: "آخر تحديث", notFound: "صفحة الحالة هذه غير موجودة أو معطلة.",
    visit: "زيارة الموقع", powered: "مدعوم من",
  },
};
