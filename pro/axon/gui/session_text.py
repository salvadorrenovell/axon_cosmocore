"""Status messages in the current desktop language. Leave stored values unchanged."""
from .lang import LanguageManager
from .panel_text import CATALOG, LANGS

ROWS="""missing|Selecciona la carpeta que contiene science.json y controls.|Select the folder containing science.json and controls.|Sélectionnez le dossier contenant science.json et controls.|Selecione a pasta que contém science.json e controls.|Выберите папку с science.json и controls.|请选择包含 science.json 和 controls 的文件夹。|اختر المجلد الذي يحتوي على science.json و controls.
clipy|Falta clipy-like en el entorno de Python.|clipy-like is missing from this Python environment.|clipy-like manque dans cet environnement Python.|Falta clipy-like neste ambiente Python.|В среде Python нет clipy-like.|Python 环境缺少 clipy-like。|بيئة بايثون تفتقر إلى clipy-like.
checks|Se requieren tres controles de Planck.|Three Planck checks are required.|Trois contrôles Planck sont requis.|São necessários três controlos Planck.|Требуются три проверки Planck.|需要三项 Planck 检查。|يلزم إجراء ثلاثة اختبارات بلانك.
data|Datos de Precision|Precision data|Données Precision|Dados do Precision|Данные Precision|Precision 数据|بيانات Precision
results|Resultados|Results|Résultats|Resultados|Результаты|结果|النتائج
log|Registro|Log|Journal|Registo|Журнал|日志|السجل
params|Parámetros|Parameters|Paramètres|Parâmetros|Параметры|参数|المعلمات
chain|Abrir cadena|Open chain|Ouvrir une chaîne|Abrir cadeia|Открыть цепь|打开链|فتح سلسلة
csv|Exportar percentiles|Export percentiles|Exporter les centiles|Exportar percentis|Экспорт процентилей|导出百分位数|تصدير المئينات
find|Buscar modelo, datos o carpeta|Search model, data or folder|Rechercher un modèle, des données ou un dossier|Pesquisar modelo, dados ou pasta|Поиск модели, данных или папки|搜索模型、数据或文件夹|ابحث عن نموذج أو بيانات أو مجلد
modes|Todos los modos|All modes|Tous les modes|Todos os modos|Все режимы|全部模式|كل الأوضاع
filters|Todos los estados;Finalizados;Con avisos;Sin finalizar|All states;Completed;With warnings;Unfinished|Tous les états;Terminés;Avec alertes;Inachevés|Todos os estados;Concluídos;Com avisos;Incompletos|Все состояния;Завершённые;С предупреждениями;Незавершённые|全部状态;已完成;有警告;未完成|كل الحالات;مكتملة;بتحذيرات;غير مكتملة
browse|Carpeta de experimentos|Experiments folder|Dossier des expériences|Pasta de experiências|Папка экспериментов|实验文件夹|مجلد التجارب
reading|Leyendo resúmenes…|Reading summaries…|Lecture des résumés…|A ler resumos…|Чтение сводок…|正在读取摘要…|جارٍ قراءة الملخصات…
skip|Registros omitidos|Skipped records|Entrées ignorées|Registos ignorados|Пропущено записей|已跳过的记录|السجلات المتخطاة
read|Resúmenes leídos|Summaries read|Résumés lus|Resumos lidos|Сводки прочитаны|摘要已读取|تمت قراءة الملخصات
light|Sin cargar cadenas|Chains not loaded|Chaînes non chargées|Cadeias não carregadas|Цепи не загружены|未加载链|لم تُحمّل السلاسل
jobs|Trabajos|Jobs|Tâches|Tarefas|Задачи|任务|المهام
warn|Avisos|Warnings|Alertes|Avisos|Предупреждения|警告|التحذيرات
ok|Sin avisos|No warnings|Aucune alerte|Sem avisos|Нет предупреждений|无警告|لا تحذيرات
empty|Elige una carpeta con trabajos de AXON o ejecuta un análisis en Lite o Precision.|Select an AXON jobs folder or run an analysis in Lite or Precision.|Choisissez un dossier de tâches AXON ou lancez une analyse dans Lite ou Precision.|Escolha uma pasta de tarefas AXON ou execute uma análise em Lite ou Precision.|Выберите папку задач AXON или запустите анализ в Lite или Precision.|请选择 AXON 任务文件夹或在 Lite 或 Precision 中运行分析。|اختر مجلد مهام AXON أو شغّل تحليلاً في Lite أو Precision.
six|Selecciona como máximo seis trabajos.|Select up to six jobs.|Sélectionnez six tâches au maximum.|Selecione até seis tarefas.|Выберите не более шести задач.|最多选择六个任务。|اختر ست مهام كحد أقصى.
common|Selecciona resultados con un parámetro común|Select results sharing a parameter|Sélectionnez des résultats ayant un paramètre commun|Selecione resultados com um parâmetro comum|Выберите результаты с общим параметром|选择具有共同参数的结果|اختر نتائج لها معلمة مشتركة
compare|Selecciona trabajos finalizados con algún parámetro común.|Select completed jobs sharing a parameter.|Sélectionnez des tâches terminées ayant un paramètre commun.|Selecione tarefas concluídas com um parâmetro comum.|Выберите завершённые задачи с общим параметром.|请选择有共同参数的已完成任务。|اختر مهام مكتملة ذات معلمة مشتركة.
different|ATENCIÓN · Datos o modos distintos. No atribuyas el cambio solo al modelo.|Different data or modes. The model alone may not explain the change.|Données ou modes différents. Le modèle seul peut ne pas expliquer le changement.|Dados ou modos diferentes. Não atribua a mudança apenas ao modelo.|Данные или режимы различаются. Смена модели не обязательно объясняет разницу.|数据或模式不同。不能把变化仅归因于模型。|البيانات أو الأوضاع مختلفة. لا تنسب التغيير إلى النموذج وحده.
tip|4–6 réplicas emcee del mismo diseño o 2–6 modelos Lite con datos comunes|4–6 emcee replicates of one design or 2–6 Lite models with shared data|4 à 6 répétitions emcee du même plan ou 2 à 6 modèles Lite sur les mêmes données|4–6 réplicas emcee do mesmo plano ou 2–6 modelos Lite com dados comuns|4–6 повторов emcee одного плана или 2–6 моделей Lite с общими данными|同一设计的 4–6 次 emcee 重复实验或基于相同数据的 2–6 个 Lite 模型|من 4 إلى 6 تكرارات emcee للتصميم نفسه أو من نموذجين إلى 6 نماذج Lite ببيانات مشتركة
complete|Finalizado|Completed|Terminé|Concluído|Завершено|已完成|مكتمل
running|Sin cierre|Unclosed|Non clôturé|Por concluir|Не закрыто|未关闭|غير مغلق
interrupted|Interrumpido|Interrupted|Interrompu|Interrompido|Прервано|已中断|متوقف
failed|Error|Failed|Échec|Falha|Ошибка|失败|فشل
cancelled|Cancelado|Cancelled|Annulé|Cancelado|Отменено|已取消|ملغى
paused|En pausa|Paused|En pause|Em pausa|Приостановлено|已暂停|متوقف مؤقتًا
recover|Recuperable|Recoverable|Récupérable|Recuperável|Восстановимо|可恢复|قابل للاستعادة
missingSummary|Sin resumen final|No final summary|Résumé final absent|Sem resumo final|Нет итоговой сводки|无最终摘要|لا ملخص نهائي
h0|Control de H₀. Estos percentiles no son una estimación cosmológica.|H₀ check. These percentiles are not cosmological estimates.|Contrôle de H₀. Ces centiles ne sont pas des estimations cosmologiques.|Controlo de H₀. Estes percentis não são estimativas cosmológicas.|Проверка H₀. Процентили не являются космологическими оценками.|H₀ 检查。这些百分位数不是宇宙学估计。|فحص H₀. هذه المئينات ليست تقديرات كونية.
uncertain|Convergencia sin evaluar. Los percentiles describen esta cadena.|Convergence has not been evaluated. Percentiles describe this chain.|Convergence non évaluée. Les centiles décrivent cette chaîne.|Convergência não avaliada. Os percentis descrevem esta cadeia.|Сходимость не проверена. Процентили описывают эту цепь.|未评估收敛性。百分位数仅描述此链。|لم يُقيّم التقارب. تصف المئينات هذه السلسلة.
resume|Se usará el último bloque confirmado. El original se conserva al reanudar.|Resume from the last confirmed block and keep the original.|Reprise au dernier bloc confirmé. L’original est conservé.|Retoma a partir do último bloco confirmado e preserva o original.|Продолжение с последнего подтверждённого блока с сохранением оригинала.|从最后确认的块继续，保留原始文件。|الاستئناف من آخر كتلة مؤكدة مع حفظ الأصل.
invalid|No se pudo verificar esta cadena.|Could not verify this chain.|Vérification de la chaîne impossible.|Não foi possível verificar esta cadeia.|Не удалось проверить цепь.|无法验证此链。|تعذر التحقق من السلسلة.
metadata|Falta un run.json válido junto a la cadena.|A valid run.json is required beside the chain.|Un fichier run.json valide est requis à côté de la chaîne.|É necessário um run.json válido junto à cadeia.|Рядом с цепью нужен корректный run.json.|链旁需要有效的 run.json。|يلزم ملف run.json صالح بجوار السلسلة.
validating|Validando Planck y preparando la cadena…|Validating Planck and preparing the chain…|Validation de Planck et préparation de la chaîne…|A validar Planck e a preparar a cadeia…|Проверка Planck и подготовка цепи…|正在验证 Planck 并准备链…|جارٍ التحقق من بلانك وتجهيز السلسلة…
pause|Pausa solicitada. Espera al guardado del bloque para cerrar la ventana.|Pause requested. Wait for the block to be saved before closing.|Pause demandée. Attendez la sauvegarde du bloc avant de fermer.|Pausa pedida. Aguarde a gravação do bloco antes de fechar.|Запрошена пауза. Дождитесь сохранения блока перед закрытием.|已请求暂停。请等待块保存后再关闭。|طُلب الإيقاف المؤقت. انتظر حفظ الكتلة قبل الإغلاق.
saved|Guardado|Saved|Enregistré|Guardado|Сохранено|已保存|تم الحفظ
first|No se completó el primer bloque|First block incomplete|Premier bloc incomplet|Primeiro bloco incompleto|Первый блок не завершён|首块未完成|الكتلة الأولى غير مكتملة
paths|Revisa el registro y las rutas de los datos.|Check the log and data paths.|Vérifiez le journal et les chemins des données.|Verifique o registo e os caminhos dos dados.|Проверьте журнал и пути данных.|检查日志和数据路径。|تحقق من السجل ومسارات البيانات.""".splitlines()
TEXT={line[0]:line[1:] for line in (r.split('|') for r in ROWS)}

def ui(key):
    return TEXT[key][LANGS.index(LanguageManager.current())]

def caption(key):
    return CATALOG[key][LANGS.index(LanguageManager.current())]

def problem(error):
    text=str(error)
    for k in ('missing','checks','clipy'):
        if text==TEXT[k][0]:
            return ui(k)
    return text
