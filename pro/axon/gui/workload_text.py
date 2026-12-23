"""Localized resource estimates. Keep numeric inputs and model identifiers separate."""
from .lang import LanguageManager

LANGS='ES EN FR PT RU ZH AR'.split()
MESSAGES={
'profiles':'Manual;Ahorro;Equilibrado|Manual;Economy;Balanced|Manuel;Économie;Équilibré|Manual;Poupança;Equilibrado|Вручную;Экономия;Баланс|手动;节能;均衡|يدوي;اقتصادي;متوازن',
'cpu':'CPU lógicas|logical CPUs|processeurs logiques|CPU lógicas|логических процессоров|逻辑处理器|معالجات منطقية',
'ram':'GiB disponibles al abrir|GiB available at launch|Gio disponibles au lancement|GiB disponíveis ao iniciar|ГиБ при запуске|GiB 启动时可用|GiB متاحة عند البدء',
'unknown':'RAM desconocida|RAM unknown|RAM inconnue|RAM desconhecida|ОЗУ неизвестно|内存未知|الذاكرة غير معروفة',
'process':'procesos|processes|processus|processos|процессы|进程|العمليات',
'serial':'Serie · ahorro|Serial · economy|Série · économie|Série · poupança|Последовательно · экономия|串行 · 节能|تسلسلي · اقتصادي',
'mode':'Control rápido de H₀;Ajuste conjunto|Quick H₀ check;Joint fit|Contrôle rapide de H₀;Ajustement conjoint|Controlo rápido de H₀;Ajuste conjunto|Проверка H₀;Совместный подбор|快速检查 H₀;联合拟合|فحص سريع لـ H₀;ملاءمة مشتركة',
'free':'Parámetros libres|Free parameters|Paramètres libres|Parâmetros livres|Свободные параметры|自由参数|المعلمات الحرة',
'samples':'muestras antes del descarte|samples before burn-in removal|échantillons avant retrait du chauffage|amostras antes do descarte|отсчётов до удаления разогрева|去除预热前的样本数|عينات قبل حذف التهيئة',
'diagnose':'Comprueba la convergencia antes de interpretar el ajuste.|Check convergence before interpreting the fit.|Vérifiez la convergence avant toute interprétation.|Verifique a convergência antes de interpretar o ajuste.|Проверьте сходимость перед интерпретацией.|解释拟合前请检查收敛性。|تحقق من التقارب قبل تفسير الملاءمة.',
'quick':'Solo varía H₀. Prueba de funcionamiento sin valor inferencial.|Only H₀ varies. Functional test only. Do not use for inference.|Seul H₀ varie. Test fonctionnel sans valeur inférentielle.|Só H₀ varia. Teste funcional sem valor inferencial.|Меняется только H₀. Тест работы без статистических выводов.|仅改变 H₀。仅用于功能测试，不能用于推断。|يتغير H₀ فقط. اختبار وظيفي لا يصلح للاستدلال.',
'bounds':'Límites de muestreo|Sampling bounds|Bornes d’échantillonnage|Limites da amostragem|Границы выборки|采样边界|حدود أخذ العينات',
'check':'Revisa los valores del nuevo experimento.|Check the new experiment settings.|Vérifiez les paramètres de l’expérience.|Verifique os valores da nova experiência.|Проверьте настройки эксперимента.|请检查新实验的设置。|تحقق من إعدادات التجربة الجديدة.',
'calls':'evaluaciones previstas|estimated evaluations|évaluations prévues|avaliações previstas|ожидаемых вычислений|预计评估次数|تقييمات متوقعة',
'base':'Datos base|Base data|Données de base|Dados de base|Базовые данные|基础数据|البيانات الأساسية',
'time':'Tiempo sin calibrar|Time not calibrated|Durée non étalonnée|Tempo não calibrado|Время не откалибровано|时间未校准|الوقت غير معاير',
'ref':'según referencia local|from local benchmark|selon le test local|segundo a referência local|по локальному тесту|据本地基准|وفق الاختبار المحلي',
'limit':'Más procesos que CPU lógicas disponibles.|More processes than available logical CPUs.|Plus de processus que de processeurs logiques.|Mais processos do que CPU lógicas.|Процессов больше, чем логических процессоров.|进程数超过可用逻辑处理器数。|عدد العمليات يتجاوز المعالجات المنطقية المتاحة.',
'low':'Memoria disponible reducida para esta carga. Prueba con menos procesos o pasos.|Low memory. Reduce processes or steps.|Mémoire faible. Réduisez les processus ou les étapes.|Pouca memória. Reduza processos ou passos.|Мало памяти. Уменьшите число процессов или шагов.|内存不足，请减少进程数或步数。|الذاكرة منخفضة. قلل العمليات أو الخطوات.',
'disk':'Poco espacio para la cadena, sus copias y las exportaciones.|Low space for chains, backups and exports.|Espace faible pour les chaînes, copies et exports.|Pouco espaço para cadeias, cópias e exportações.|Мало места для цепей, копий и экспорта.|链、备份和导出的空间不足。|مساحة محدودة للسلاسل والنسخ والتصدير.',
'long':'Carga extensa. Revisa la duración y el tamaño de la cadena.|Long job. Check duration and chain size.|Calcul long. Vérifiez la durée et la taille de chaîne.|Cálculo longo. Verifique a duração e o tamanho da cadeia.|Долгая задача. Проверьте время и размер цепи.|任务较大，请检查时长和链大小。|مهمة طويلة. راجع المدة وحجم السلسلة.',
'backup':'Las copias de seguridad pueden superar 10 GiB de escritura. Considera bloques mayores.|Backups may write over 10 GiB. Consider larger blocks.|Les sauvegardes peuvent dépasser 10 Gio en écriture. Agrandissez les blocs.|As cópias podem escrever mais de 10 GiB. Considere blocos maiores.|Объём записи копий может превысить 10 ГиБ. Увеличьте блоки.|备份写入量可能超过 10 GiB，请增大区块。|قد تتجاوز كتابة النسخ 10 GiB. جرّب كتلًا أكبر.',
'review':'Revisar recursos|Review resources|Vérifier les ressources|Verificar recursos|Проверить ресурсы|检查资源|مراجعة الموارد',
'confirm':'¿Ejecutar de todos modos?|Run anyway?|Exécuter quand même ?|Executar mesmo assim?|Всё равно запустить?|仍要运行吗？|تشغيل على أي حال؟'
}

def msg(key):
    return MESSAGES[key].split('|')[LANGS.index(LanguageManager.current())]
