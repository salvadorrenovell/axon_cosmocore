"""Static UI captions. Never rewrite editable values, model keys or table cells."""
from PyQt6.QtWidgets import QPushButton,QLabel,QTableWidget,QCheckBox
from PyQt6.QtCore import QObject,QEvent
from .lang import LanguageManager

LANGS='ES EN FR PT RU ZH AR'.split()
ROWS="""Estimar coste|Estimate cost|Estimer le coût|Estimar custo|Оценить затраты|估算成本|تقدير التكلفة
Iniciar|Start|Démarrer|Iniciar|Начать|开始|بدء
Reanudar|Resume|Reprendre|Retomar|Продолжить|继续|استئناف
Detener|Stop|Arrêter|Parar|Остановить|停止|إيقاف
Carpeta|Folder|Dossier|Pasta|Папка|文件夹|المجلد
+ Añadir ajuste|+ Add fit|+ Ajouter un ajustement|+ Adicionar ajuste|+ Добавить подбор|+ 添加拟合|إضافة ملاءمة
Quitar|Remove|Retirer|Remover|Удалить|移除|إزالة
Abrir plan|Open plan|Ouvrir le plan|Abrir plano|Открыть план|打开计划|فتح الخطة
Guardar plan|Save plan|Enregistrer le plan|Guardar plano|Сохранить план|保存计划|حفظ الخطة
Ejecutar plan|Run plan|Exécuter le plan|Executar plano|Запустить план|执行计划|تنفيذ الخطة
Investigar|Investigate|Examiner|Investigar|Исследовать|研究|بحث
Fiabilidad|Reliability|Fiabilité|Fiabilidade|Надёжность|可靠性|الموثوقية
Abrir|Open|Ouvrir|Abrir|Открыть|打开|فتح
Guardar|Save|Enregistrer|Guardar|Сохранить|保存|حفظ
+ Nodo|+ Node|+ Nœud|+ Nó|+ Узел|+ 节点|إضافة عقدة
Quitar fila|Remove row|Supprimer la ligne|Remover linha|Удалить строку|删除行|حذف الصف
Vista previa|Preview|Aperçu|Pré-visualizar|Просмотр|预览|معاينة
Aplicar al análisis|Apply to analysis|Appliquer à l’analyse|Aplicar à análise|Применить к анализу|应用到分析|تطبيق على التحليل
Explorar resultados   /   Diagnóstico y figuras|Explore results and diagnostics|Résultats et diagnostics|Resultados e diagnósticos|Результаты и диагностика|结果与诊断|النتائج والتشخيص
+   Añadir a experimentos|+ Add to experiments|+ Ajouter aux expériences|+ Adicionar às experiências|+ В эксперименты|+ 添加到实验|إضافة إلى التجارب
Carpeta de datos…|Data folder…|Dossier de données…|Pasta de dados…|Папка данных…|数据目录…|مجلد البيانات…
Ver parámetros y límites|Parameters and bounds|Paramètres et bornes|Parâmetros e limites|Параметры и границы|参数和边界|المعلمات والحدود
Ejecutar|Run|Exécuter|Executar|Выполнить|运行|تشغيل
Abrir cadena…|Open chain…|Ouvrir une chaîne…|Abrir cadeia…|Открыть цепь…|打开链…|فتح سلسلة…
Pausar al guardar|Pause on save|Pause à la sauvegarde|Pausar ao guardar|Пауза при сохранении|保存时暂停|إيقاف مؤقت عند الحفظ
Exportar CSV|Export CSV|Exporter en CSV|Exportar CSV|Экспорт CSV|导出 CSV|تصدير CSV
Diagnóstico conjunto|Joint diagnostics|Diagnostic conjoint|Diagnóstico conjunto|Общая диагностика|联合诊断|تشخيص مشترك
Mis trabajos|My jobs|Mes tâches|Os meus trabalhos|Мои задачи|我的任务|مهامي
Elegir carpeta…|Select folder…|Choisir un dossier…|Escolher pasta…|Выбрать папку…|选择文件夹…|اختيار مجلد…
Actualizar|Refresh|Actualiser|Atualizar|Обновить|刷新|تحديث
Abrir carpeta|Open folder|Ouvrir le dossier|Abrir pasta|Открыть папку|打开文件夹|فتح المجلد
Ver en Precision|View in Precision|Voir dans Precision|Ver no Precision|Открыть в Precision|在 Precision 中查看|عرض في Precision
Explorar resultado|Explore result|Explorer le résultat|Explorar resultado|Изучить результат|查看结果|استكشاف النتيجة
Seleccionar hasta 6|Select up to 6|Sélectionner jusqu’à 6|Selecionar até 6|Выбрать до 6|最多选择 6 项|تحديد حتى 6
Figura SVG|SVG figure|Figure SVG|Figura SVG|График SVG|SVG 图形|رسم SVG
Informe PDF|PDF report|Rapport PDF|Relatório PDF|Отчёт PDF|PDF 报告|تقرير PDF
Exportar JSON|Export JSON|Exporter en JSON|Exportar JSON|Экспорт JSON|导出 JSON|تصدير JSON
Máximo|Maximum|Maximum|Máximo|Максимум|最大值|الحد الأقصى
Mínimo|Minimum|Minimum|Mínimo|Минимум|最小值|الحد الأدنى
Descarte|Burn-in|Chauffe|Descarte inicial|Разогрев|预热|عينات التهيئة
Bloque|Block|Bloc|Bloco|Блок|区块|كتلة
Semilla|Seed|Graine|Semente|Зерно|随机种子|البذرة
Semillas consecutivas|Consecutive seeds|Graines successives|Sementes consecutivas|Последовательные зерна|连续种子|بذور متتالية
Procesos|Processes|Processus|Processos|Процессы|进程|العمليات
Recursos|Resources|Ressources|Recursos|Ресурсы|资源|الموارد
NUEVO EXPERIMENTO|NEW EXPERIMENT|NOUVELLE EXPÉRIENCE|NOVA EXPERIÊNCIA|НОВЫЙ ЭКСПЕРИМЕНТ|新实验|تجربة جديدة
Modelo|Model|Modèle|Modelo|Модель|模型|النموذج
Ejecución|Run|Exécution|Execução|Запуск|运行|التشغيل
Caminantes|Walkers|Marcheurs|Caminhantes|Блуждатели|游走者|المشاة
Pasos|Steps|Étapes|Passos|Шаги|步数|الخطوات
Experimentos|Experiments|Expériences|Experiências|Эксперименты|实验|التجارب
Motor|Engine|Moteur|Motor|Движок|引擎|المحرك
Método|Method|Méthode|Método|Метод|方法|الطريقة
Datos|Data|Données|Dados|Данные|数据|البيانات
Estado|Status|État|Estado|Статус|状态|الحالة
Libre|Free|Libre|Livre|Свободный|自由|حر
Parámetro|Parameter|Paramètre|Parâmetro|Параметр|参数|المعلمة
Mediana|Median|Médiane|Mediana|Медиана|中位数|الوسيط
Inicio|Initial|Initial|Inicial|Начало|初值|البداية
Fecha|Date|Date|Data|Дата|日期|التاريخ
Modo|Mode|Mode|Modo|Режим|模式|الوضع
Revisión|Review|Révision|Revisão|Проверка|审核|المراجعة
Energía oscura   /   w(a)|Dark energy / w(a)|Énergie noire / w(a)|Energia escura / w(a)|Тёмная энергия / w(a)|暗能量 / w(a)|الطاقة المظلمة / w(a)
Revisar datos|Check data|Vérifier les données|Verificar dados|Проверить данные|检查数据|فحص البيانات
Datos disponibles   ·   clipy|Data available · clipy|Données disponibles · clipy|Dados disponíveis · clipy|Данные доступны · clipy|数据可用 · clipy|البيانات متاحة · clipy
Añade la configuración actual o abre un plan guardado.|Add the current setup or open a saved plan.|Ajoutez la configuration actuelle ou ouvrez un plan enregistré.|Adicione a configuração atual ou abra um plano guardado.|Добавьте текущие настройки или откройте план.|添加当前配置或打开已有计划。|أضف الإعدادات الحالية أو افتح خطة محفوظة.
Comparar   /   Mediana e intervalo P16–P84|Compare / Median and P16–P84 range|Comparer / Médiane et intervalle P16–P84|Comparar / Mediana e intervalo P16–P84|Сравнить / Медиана и интервал P16–P84|比较 / 中位数和 P16–P84 区间|مقارنة / الوسيط والنطاق P16–P84
Muestreo adaptativo    /    Metropolis · 6 cadenas independientes|Adaptive sampling / Metropolis · 6 independent chains|Échantillonnage adaptatif / Metropolis · 6 chaînes indépendantes|Amostragem adaptativa / Metropolis · 6 cadeias independentes|Адаптивная выборка / Метрополис · 6 независимых цепей|自适应采样 / Metropolis · 6 条独立链|أخذ عينات تكيفي / متروبوليس · 6 سلاسل مستقلة
Usa Ctrl o Mayús para seleccionar varias filas. La gráfica compara resúmenes guardados.|Use Ctrl or Shift to select rows. The plot compares saved summaries.|Utilisez Ctrl ou Maj pour sélectionner plusieurs lignes. Le graphique compare les résumés enregistrés.|Use Ctrl ou Shift para selecionar linhas. O gráfico compara resumos guardados.|Выберите строки с Ctrl или Shift. График сравнивает сохранённые сводки.|用 Ctrl 或 Shift 多选行。图表比较已保存的摘要。|استخدم Ctrl أو Shift لتحديد عدة صفوف. يقارن الرسم الملخصات المحفوظة.
Sin cadenas guardadas. Ejecuta un control o abre una cadena existente.|No saved chains. Run a check or open an existing chain.|Aucune chaîne enregistrée. Lancez un contrôle ou ouvrez une chaîne.|Sem cadeias guardadas. Execute um controlo ou abra uma cadeia.|Цепей нет. Запустите проверку или откройте цепь.|没有已保存的链。运行检查或打开已有链。|لا توجد سلاسل محفوظة. شغّل فحصًا أو افتح سلسلة.
Acelerar LCDM, wCDM, oLCDM o CPL · CAMB / Pantheon agrupado + DESI|Accelerate LCDM, wCDM, oLCDM or CPL · CAMB / binned Pantheon + DESI|Accélérer LCDM, wCDM, oLCDM ou CPL · CAMB / Pantheon groupé + DESI|Acelerar LCDM, wCDM, oLCDM ou CPL · CAMB / Pantheon agrupado + DESI|Ускорить LCDM, wCDM, oLCDM или CPL · CAMB / сгруппированный Pantheon + DESI|加速 LCDM、wCDM、oLCDM 或 CPL · CAMB / 分箱 Pantheon + DESI|تسريع LCDM أو wCDM أو oLCDM أو CPL · CAMB / Pantheon المجمّع + DESI
Edita de 3 a 8 nodos. El último debe estar en a = 1. Activa Libre para inferir w entre los límites de esa fila. Los demás valores quedan fijos. Solo CAMB, sin contraste CLASS.|Edit 3 to 8 nodes, ending at a = 1. Enable Free to infer w within that row’s bounds. Other values stay fixed. CAMB only, without CLASS comparison.|Modifiez 3 à 8 nœuds, le dernier à a = 1. Cochez Libre pour estimer w entre les bornes de la ligne. Les autres valeurs restent fixes. CAMB seul, sans comparaison CLASS.|Edite 3 a 8 nós, terminando em a = 1. Ative Livre para inferir w nos limites da linha. Os demais valores ficam fixos. Apenas CAMB, sem comparação CLASS.|Укажите 3–8 узлов, последний при a = 1. Отметьте «Свободный» для оценки w в границах строки. Остальные значения фиксированы. Только CAMB без сравнения с CLASS.|编辑 3 至 8 个节点，最后一个为 a = 1。勾选自由可在该行范围内推断 w，其余值固定。仅使用 CAMB，不与 CLASS 比较。|عدّل من 3 إلى 8 عقد تنتهي عند a = 1. اختر حر لاستنتاج w ضمن حدود الصف. تبقى بقية القيم ثابتة. يستخدم CAMB فقط دون مقارنة مع CLASS.
Usa los datos y la cosmología actuales. Ejecución en serie con propuesta fija. Termina después de dos controles consecutivos con R̂ < 1,01 y ESS central y de colas ≥ 400, desde 1.000 pasos útiles, o al alcanzar el máximo. Revisa los avisos antes de interpretar.|Uses current data and cosmology. Serial runs with a fixed proposal. After 1,000 retained steps, stops after two consecutive checks with R̂ < 1.01 and bulk and tail ESS ≥ 400, or at the maximum. Review warnings before interpretation.|Données et cosmologie actuelles. Exécution en série à proposition fixe. Dès 1 000 pas retenus, arrêt après deux contrôles consécutifs avec R̂ < 1,01 et ESS central et de queue ≥ 400, ou au maximum. Consultez les avertissements.|Dados e cosmologia atuais. Execução em série com proposta fixa. A partir de 1.000 passos úteis, termina após dois controlos seguidos com R̂ < 1,01 e ESS central e de caudas ≥ 400 ou no máximo. Reveja os avisos.|Текущие данные и космология. Последовательный запуск с фиксированным предложением. После 1000 полезных шагов остановка при двух проверках подряд с R̂ < 1,01 и ESS центра и хвостов ≥ 400 либо на пределе. Проверьте предупреждения.|使用当前数据和宇宙学模型，串行运行，提议分布固定。保留 1000 步后，连续两次满足 R̂ < 1.01 且中心和尾部 ESS ≥ 400 时停止，或达到上限停止。解释前请查看警告。|تستخدم البيانات والنموذج الحاليين مع تشغيل تسلسلي وتوزيع اقتراح ثابت. بعد 1000 خطوة محتفظ بها يتوقف عند تحقق R̂ < 1.01 وESS للوسط والذيول ≥ 400 في فحصين متتاليين أو عند الحد الأقصى. راجع التحذيرات.""".splitlines()
CATALOG={row[0]:row for row in (line.split('|') for line in ROWS)}
CATALOG['Reanudar…']=[v+'…' for v in CATALOG['Reanudar']]


class PanelText(QObject):
    def __init__(self,window):
        super().__init__(window)
        self.index=LANGS.index(LanguageManager.current())

    def apply(self,item):
        if isinstance(item,QTableWidget):
            for i in range(item.columnCount()):
                header=item.horizontalHeaderItem(i)
                if header and header.text() in CATALOG:
                    header.setText(CATALOG[header.text()][self.index])
        elif isinstance(item,(QPushButton,QLabel,QCheckBox)):
            row=CATALOG.get(item.text())
            if row:
                item.setText(row[self.index])

    def translate(self,root):
        for widget in root.findChildren((QPushButton,QLabel,QTableWidget,QCheckBox)):
            self.apply(widget)

    def translate_active(self,index):
        if index>=0:
            self.translate(self.parent().workspace.widget(index))

    def eventFilter(self,item,event):
        if event.type()==QEvent.Type.Show and isinstance(item,(QPushButton,QLabel,QTableWidget,QCheckBox)):
            if self.parent().isAncestorOf(item):
                self.apply(item)
        return False


def install(window):
    if LanguageManager.current()=='ES':
        return
    from PyQt6.QtWidgets import QApplication
    window.panel_text=PanelText(window)
    window.panel_text.translate(window)
    window.workspace.currentChanged.connect(window.panel_text.translate_active)
    QApplication.instance().installEventFilter(window.panel_text)
