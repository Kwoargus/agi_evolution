BEGIN;

INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ecc3061e-cdb5-43d2-84dd-d9d1900c7183',
    'антенна',
    'CONCEPT',
    '{"properties": ["длина волны", "полоса частот", "эффективность", "направленность", "максимальная мощность"]}'::jsonb,
    'Антенна — это устройство для приема и передачи радиоволн, которое конвертирует электромагнитные волны в электрические сигналы или наоборот. Она играет ключевую роль в беспроводной связи, телевидении и других системах радиоизлучения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4042c0c4-2524-4cb9-b990-4cd5f7cfff78',
    'арифметико-логическое устройство',
    'CONCEPT',
    '{"properties": ["выполнение арифметических и логических операций", "обработка данных на уровне битов", "поддержка операций сложения, вычитания, сравнения", "интеграция с другими компонентами процессора"]}'::jsonb,
    'Арифметико-логическое устройство (ALU) — это ключевая часть процессора, отвечающая за выполнение арифметических и логических операций. Оно обрабатывает данные на уровне битов и может выполнять операции сложения, вычитания, сравнения значений и других базовых вычислений.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '442db150-d834-4fc9-b75b-3a0a1b1a3bda',
    'аэродинамические рули',
    'CONCEPT',
    '{"properties": ["Управление поворотами", "Минимальное сопротивление воздуху", "Изменяемая форма для точного контроля", "Эффективность на различных скоростях", "Компактность и легкость"]}'::jsonb,
    'Аэродинамические рули представляют собой небольшие панели, установленные на крыле самолета или другом летательном аппарате. Они служат для управления поворотами аппарата в воздухе и могут использоваться как дополнение к главнымaileruям или вместо них при необходимости маневрирования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '943afe56-7fd6-45ee-9001-2df5df8e6e63',
    'багор',
    'CONCEPT',
    '{"properties": ["состоит из троса и кольца", "используется для подъема людей и грузов", "закрепляется на стенах зданий", "ручной механизм", "необходим для обеспечения безопасности при работе на высоте"]}'::jsonb,
    'Багор — это устройство для подъема людей и грузов на высоту, используемое в основном при строительстве или ремонте зданий. Оно состоит из троса, который закреплен на вершине стены или фасада здания и кольца для подъема человека или груза.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd023bbf9-58ed-423d-83b6-1bc18ec30ab3',
    'база',
    'CONCEPT',
    '{"properties": ["данные", "структура", "производительность", "безопасность"]}'::jsonb,
    'База является основным компонентом системы хранения данных, обеспечивающим структурированное представление информации и доступ к ней. Она поддерживает операции ввода-вывода, управление данными и обеспечивает их целостность и надежность.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '83c955e5-837d-4f58-b717-acf67d58fc47',
    'бак с хладоагентом',
    'CONCEPT',
    '{"properties": ["объем", "материал изготовления", "температуровыдержка", "присоединительные элементы"]}'::jsonb,
    'Бак с хладоагентом используется для временного хранения и подачи хладагента в систему охлаждения, обеспечивая стабильное давление и температуру внутри системы. Он также играет роль в регенерации хладагента путем его испарения и конденсации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a6d97668-ae06-4774-9468-931034bfb33f',
    'блок развёртки',
    'CONCEPT',
    '{"properties": ["разделение сигнала", "выходные порты", "компактность", "надежность", "электромагнитная совместимость"]}'::jsonb,
    'Блок развёртки является ключевым компонентом системы связи, который используется для разделения входного сигнала на несколько выходных сигналов. Этот процесс позволяет одновременно передавать и принимать данные по разным каналам или направлениям.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7e18d915-37da-42e1-8aa9-fa8b3788c612',
    'блок управления',
    'CONCEPT',
    '{"properties": ["координация процессов", "контроль устройств", "выполнение команд", "адаптация к условиям", "отладка и диагностика"]}'::jsonb,
    'Блок управления является центральным элементом системы, отвечающим за координацию и контроль всех процессов. Он обеспечивает функционирование подключенных устройств и систем в соответствии с заданными параметрами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ae5cad5e-373f-4409-a879-145194f324de',
    'болт',
    'CONCEPT',
    '{"properties": ["головка", "резьба", "материал", "длина", "диаметр"]}'::jsonb,
    'Болт — это тип соединительной детали, используемой для крепления металлических или других материалов. Он состоит из головки и стержня с резьбой, который вкручивается в отверстие для создания прочного соединения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0ab4e75e-468c-4a16-aef0-b98c850bc4e5',
    'большое гиперболическое зеркало',
    'CONCEPT',
    '{"properties": ["Фокусирующее действие", "Высокая точность фокусировки", "Эффективное использование солнечного излучения", "Материал изготовления"]}'::jsonb,
    'Большое гиперболическое зеркало представляет собой концентрирующее зеркальное устройство, используемое для фокусирования солнечного излучения на небольшую область. Такие зеркала обычно имеют форму гиперболического параболоида и могут быть применены в сферах энергетики, промышленной обработки материалов и тепловых двигателях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'abc5cc18-fe56-4425-a6db-ab62ddb60201',
    'вал привода силового агрегата',
    'CONCEPT',
    '{"properties": ["材质", "转速范围", "直径尺寸", "表面处理", "承载能力"]}'::jsonb,
    'Вал привода силового агрегата является ключевым компонентом, который передает механическую энергию от двигателя к трансмиссии или другим механизмам. Он обеспечивает точность и эффективность передачи крутящего момента.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e6ffc228-5f9a-48ab-ad0f-21f49daa7c0d',
    'вал с зубчатыми колёсами',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с вал с зубчатыми колёсами',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4aed429f-bbd7-4dc5-94a6-cbe74f6e2aa3',
    'ведро',
    'CONCEPT',
    '{"properties": ["形状", "容量", "材质", "开口设计", "便携性"]}'::jsonb,
    'Ведро — это емкость с открытым верхом, обычно имеющая форму цилиндра или конуса, используемая для переноски и хранения различных материалов, таких как вода, песок или мусор.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '433da386-7b24-4b39-8a53-8a7ba9d95356',
    'весло',
    'CONCEPT',
    '{"properties": ["材料", "长度", "形状", "材质", "平衡性"]}'::jsonb,
    'Весло — это лодочное рулевое устройство, используемое для управления движением лодки по воде путем перпендикулярных махов. Оно состоит из длинной жесткой палки с широким краем или лопастью на одном конце.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cf4114dd-6c80-470e-94f4-964fc607c632',
    'винт фокусировки',
    'CONCEPT',
    '{"properties": ["可调节性", "精度", "耐用性", "操作简便性"]}'::jsonb,
    'Винт фокусировки — это механический элемент, используемый для微调对焦，通常在相机镜头或显微镜等光学设备中。通过旋转该部件可以调整透镜与成像平面之间的距离，从而实现精确聚焦。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '680c067e-f757-4820-965b-59dcb4c90f02',
    'внешний обод',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с внешний обод',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1cfcdd37-aefa-42d7-992e-7dad034faa89',
    'внутренний обод',
    'CONCEPT',
    '{"properties": ["材质", "直径和厚度", "承载能力", "耐磨性"]}'::jsonb,
    'Внутренний обод является внутренней частью колеса, которая соединяет шину с ходовой системой автомобиля и обеспечивает передачу крутящего момента от аxиля до шины. Он играет ключевую роль в обеспечении безопасности и стабильности движения транспортного средства.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9f002c02-e25b-49fd-813d-9c7014966359',
    'вторичный вал',
    'CONCEPT',
    '{"properties": ["переработка вторичного сырья", "механическое действие", "эффективность обработки", "энергопотребление", "гибкость применения"]}'::jsonb,
    'Вторичный вал представляет собой механизм, который используется для переработки вторичного сырья (например, отходов или ресурсов) в целях их обработки и преобразования в более ценную форму. Он играет ключевую роль в процессах сортировки, измельчения и очистки материалов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd199127c-3b7e-423f-9e46-15f078055d7e',
    'втулка',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с втулка',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8d693817-726d-4af5-b2a2-01205e418418',
    'входной вал',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с входной вал',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '16e51f86-26e4-4999-bf87-37a00d2b61ae',
    'выключатель',
    'CONCEPT',
    '{"properties": ["тип (механический/нажатий/автоматический)", "контакты", "/classes", "скорость открытия/закрытия", "защитные функции"]}'::jsonb,
    'Выключатель - это устройство, предназначенное для переключения электрического тока на или с нагрузки. Оно может быть механическим или нажатием, а также автоматическим и включаться по определенным условиям.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a9068504-9eeb-49cb-95eb-8677bf84e210',
    'выходной вал',
    'CONCEPT',
    '{"properties": ["材料强度", "直径尺寸", "转速承受能力", "表面处理"]}'::jsonb,
    'Выходной вал является ключевым компонентом机械设备的输出轴是关键组件之一，用于将动力从传动系统传递到机器的工作部件。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cab149c7-2760-47a1-bada-001ef69812c5',
    'выходной контакт',
    'CONCEPT',
    '{"properties": ["类型", "接触方式", "耐久性", "信号传输能力", "兼容性"]}'::jsonb,
    'Выходной контакт — это элемент системы, который используется для передачи сигнала или тока из одного устройства в другое. Он может быть механическим или электронным и предназначен для обеспечения связи между различными компонентами системы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a7c9839c-c4fc-468b-9c72-dc46265877c4',
    'гвоздь',
    'CONCEPT',
    '{"properties": ["материал", "головка", "острие", "длина"]}'::jsonb,
    'Гвоздь — это металический или деревянный элемент, используемый для соединения материалов путем проникновения в них и сжатия. Гвозди обычно имеют конусообразную головку и тонкое острие.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e0429ad3-5f5d-4edb-bee2-c4d4a79dc0f9',
    'генератор тока',
    'CONCEPT',
    '{"properties": ["能量转换", "输出电压和电流", "效率", "应用场景多样性", "维护要求"]}'::jsonb,
    'Генератор тока — это устройство, предназначенное для преобразования другого типа энергии (например, механической или химической) в электричество. Оно может быть как стационарным, так и мобильным, с различными типами выработки энергии, такими как гидрогенераторы, батареи или турбогенераторы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '32a79ef6-5a5c-4ede-acc4-40606df4c3a1',
    'горшок',
    'CONCEPT',
    '{"properties": ["材质", "大小和形状", "排水孔", "透气性", "颜色"]}'::jsonb,
    'Горшок — это контейнер для выращивания растений, обычно сделанный из керамики, дерева или пластика. Он обеспечивает необходимое пространство для корней и питательные вещества для растения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2dd3aa26-7804-4723-91a7-c12674c02141',
    'граммофон',
    'CONCEPT',
    '{"properties": ["спику", "пластинка (грампластинка)", "механизм привода", "динамик или амплитудно-частотный преобразователь", "усилитель звука"]}'::jsonb,
    'Граммофон — это устройство для воспроизведения музыкальных записей, сделанных на грампластинках. Оно включает в себя тонкий игольчатый стержень (спику), который проходит по рельефной поверхности пластинки и преобразует механические колебания в электричесные сигналы, воспроизводимые аудиосистемой.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a6974cb1-0b7d-45b5-8c74-964112aacb89',
    'демодулятор',
    'CONCEPT',
    '{"properties": ["支持解调不同类型的调制信号", "能够从调制信号中恢复原始信息", "具有处理模拟和数字信号的能力", "具备高信噪比和低失真特性"]}'::jsonb,
    'Демодулятор — это устройство или программное обеспечение, предназначенное для извлечения исходных сигналов из модулированного сигнала. Он способен распознавать и декодировать различные типы модуляции, такие как AM, FM или PM.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f73e9bb5-e965-4d48-91d7-647e59416bc6',
    'жернов',
    'CONCEPT',
    '{"properties": ["вращение", "зубья/шипы", "сцепление материалов", "износостойкость", "мощность"]}'::jsonb,
    'Жернов — это механический механизм для перемалывания материалов, состоящий из двух или более колец с зубьями или шипами, которые вращаются вокруг оси и взаимодействуют друг с другом для измельчения вещества.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '370cf9dc-27c8-47ee-985a-f7e4df600256',
    'забор',
    'CONCEPT',
    '{"properties": ["материал", "высота", "тип конструкции", "функциональность"]}'::jsonb,
    'Забор представляет собой структуру, предназначенную для ограждения территории и обеспечения безопасности. Он может быть выполнен из различных материалов, таких как металл, бетон или дерево, и имеет различные формы и высоты в зависимости от назначения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ab99df0c-5e51-46d5-bd79-55806954b2f4',
    'заземление',
    'CONCEPT',
    '{"properties": ["Физическое соединение с землей", "Обеспечение безопасности от электрического удара", "Создание нулевого потенциала", "Уменьшение риска возгорания и взрыва", "Предотвращение повреждения оборудования"]}'::jsonb,
    'Заземление — это процесс соединения части электрической системы с землей для обеспечения безопасности и предотвращения непреднамеренного напряжения. Оно включает установку проводов или шин, которые физически подключены к земле, чтобы создать безопасный путь для тока при возникновении аварийных ситуаций.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b8be3679-5ca0-4a10-b03f-8d8023e2f9b2',
    'затвор',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с затвор',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '27d7efd9-8773-4854-86b5-fbe6fe1fbeb3',
    'звуковая бороздка',
    'CONCEPT',
    '{"properties": ["составляющая аудионосителя", "позволяет воспроизвести звук", "длина и форма влияют на качество воспроизведения", "чувствительна к механическим воздействиям", "присутствует в компакт-дисках и других форматах"]}'::jsonb,
    'Звуковая бороздка — это специальная конструкция, созданная для фиксации и воспроизведения звука на аудионосителях. Она состоит из неглубокой вдавленной линии или канала, который проходит через пластину, обычно сделанную из медицинской бумаги или полимера.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '05e1cfa1-2ab0-49f5-a954-cb24955b72ad',
    'звуковой динамик',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с звуковой динамик',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '37029e25-784d-4854-af4c-76a05a2848a8',
    'зубчатое колесо',
    'CONCEPT',
    '{"properties": ["зубья", "модуль", "число звездочек (петель)", "угол наклона зубьев", "материал"]}'::jsonb,
    'Зубчатое колесо — это механический элемент, состоящий из стержней с зубьями, которые передают вращение от одного вала к другому безRelative motion. Используется для изменения скорости и силы вращения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0b3e6e2a-c11e-45ac-a37e-c9a6eef1a0e5',
    'игла',
    'CONCEPT',
    '{"properties": ["острота", "длина", "материал", "гибкость", "для медицинского использования"]}'::jsonb,
    'Игла — это тонкий металлический или пластиковый элемент, используемый для инъекций и других медицинских процедур. Она состоит из стержня с острым концом и рукоятки, которая обеспечивает контроль над движением иглы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0495d93c-abd6-4de4-a4e3-dc4f13e75b47',
    'индикатор',
    'CONCEPT',
    '{"properties": ["状态", "显示类型", "响应时间", "灵敏度", "工作温度范围"]}'::jsonb,
    'Индикатор — это устройство или система, предназначенная для отображения состояния или значения параметра. Он может быть физическим (например, световой диод) или цифровым (например, графический интерфейс на экране компьютера).',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4c7682ab-134d-4d39-8855-71788347d6b4',
    'испаритель',
    'CONCEPT',
    '{"properties": ["нагрев жидкости", "эффективность теплообмена", "выделение пара", "температурный диапазон", "массообмен"]}'::jsonb,
    'Иsparитель — это устройство, предназначенное для нагрева жидкости до точки кипения и последующего испарения. В процессе работы он обеспечивает эффективный теплообмен между входящим потоком жидкости и выходящим паром или газом.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'fac8c4cc-a4c9-47ea-b8cf-2563d69515f4',
    'исток',
    'CONCEPT',
    '{"properties": ["основной вход", "управление потоком", "стабильность поступления", "начало системы", "входной источник"]}'::jsonb,
    'Концептуальный узел «исток» представляет собой основной входной источник или начало системы, откуда начинается поток данных, энергии или материала. Этот узел имеет функцию управления потоком и обеспечивает стабильное поступление ресурсов в систему.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c784dc4c-1623-4b9c-bc9c-9cfabcada766',
    'источник света',
    'CONCEPT',
    '{"properties": ["类型", "发光效率", "能耗", "光谱特性", "使用寿命"]}'::jsonb,
    'Источник света — это устройство, предназначенное для преобразования электрической энергии в световую энергию. Это может быть лампа, светодиод или другой вид освещения, который обеспечивает освещение пространства.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6b87c42d-a7b9-4d73-b7d3-1c876a3eea02',
    'источник тока',
    'CONCEPT',
    '{"properties": ["类型", "输出电压", "功率输出", "效率", "稳定性"]}'::jsonb,
    'Источник тока — это устройство, предназначенное для преобразования других видов энергии в электрический ток. Он может быть стационарным или мобильным и используется в различных системах для обеспечения электроэнергией.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e2a1f95d-f36f-411c-84c5-3f962738495a',
    'казан',
    'CONCEPT',
    '{"properties": ["высокая производительность", "масштабируемость", "реализация в реальном времени", "гибкая архитектура", "инструменты для управления данными"]}'::jsonb,
    'Казан является концептуальным узлом, представляющим собой комплексную систему для обработки и анализа больших объемов данных в реальном времени. Он обеспечивает высокую производительность и масштабируемость благодаря своей гибкой архитектуре и инструментам для управления данными.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c11159cb-ceb5-4d8a-bb4f-d931b7667292',
    'камера сгорания',
    'CONCEPT',
    '{"properties": ["температура сгорания", "давление", "эффективность горения", "материалы конструкции", "температурный диапазон работы"]}'::jsonb,
    'Камера сгорания — это закрытый объем, где происходит процесс горения топлива и воздуха под контролируемыми условиями давления и температуры. Она обеспечивает эффективное преобразование химической энергии топлива в тепловую энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '369d7682-8ee4-45e6-8a9a-1e1437ac3ee2',
    'карбюратор',
    'CONCEPT',
    '{"properties": ["составление топливно-воздушной смеси", "регулировка подачи топлива", "температурный диапазон работы", "точность подачи топлива", "механизмы регулировки"]}'::jsonb,
    'Карбюратор — это устройство для смешивания топлива с воздухом до получения топливно-воздушной смеси, необходимой для работы внутреннего сгорания. Оно обеспечивает подачу правильного соотношения топлива и воздуха в цилиндры двигателя.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ef960928-2f86-47ff-b0b3-46569105072b',
    'кастрюля',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с кастрюля',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'aadbd394-fbe4-4aea-8319-22075bb9af10',
    'катапульта',
    'CONCEPT',
    '{"properties": ["механизм запуска", "максимальный угол наклона", "масса брошенного объекта", "сила запуска", "дальность бросания"]}'::jsonb,
    'Катапульта — это механическое устройство, используемое для бросания тяжелых предметов на значительное расстояние с помощью пружинного или цепного механизма при запуске.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1963a9ea-83f6-4ccd-9292-43e4625f4185',
    'катушка из медной проволоки',
    'CONCEPT',
    '{"properties": ["материал проволоки (медная)", "форма катушки (спиральная или цилиндрическая)", "применение в электромагнитных устройствах", "высокая conductивность", "возможность магнитной индукции"]}'::jsonb,
    'Катушка из медной проволоки представляет собой спиралевидную или цилиндрическую конструкцию, состоящую из медного провода, используемого для создания электромагнитных полей в различных приборах и устройствах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '430c1bda-acc3-4754-bbb3-c3cc729f79f3',
    'катушка индуктивности',
    'CONCEPT',
    '{"properties": ["индуктивность", "сопротивление переменного тока", "мощность работы", "частота резонанса", "размеры и форма сердцевины"]}'::jsonb,
    'Катушка индуктивности — это электрический компонент, состоящий из обмотки провода вокруг магнитной сердцевины. Она используется для создания сопротивления переменному току и хранения энергии в магнитном поле.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8b5f1499-9214-49de-8547-42ffc9c899c9',
    'клубок нити',
    'CONCEPT',
    '{"properties": ["составляющие нити", "плетение или сплетение", "сложная структура", "перекрестия и узлы"]}'::jsonb,
    'Клубок нити представляет собой сплетение нитей, связанных вместе, что создает сложную структуру с множеством перекрестий и узлов. Такое концептуальное представление может быть использовано для описания сложных систем или процессов, где элементы тесно связаны друг с другом.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '44ab4379-de00-4757-b173-ca4c958043c4',
    'колба',
    'CONCEPT',
    '{"properties": ["材质", "封闭端口", "开放端口", "透明度"]}'::jsonb,
    'Колба — это технический элемент, обычно имеющий форму стеклянной или пластиковой трубки с открытым верхом и закрытой нижней частью. Она используется для хранения и транспортировки жидкостей или газов в различных инженерных системах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e278fb3d-edf7-4365-99e4-4156bb9402bd',
    'колебательный контур',
    'CONCEPT',
    '{"properties": ["Катушка индуктивности", "Конденсатор", "Максимальная частота колебаний", "Энергия хранения", "Селективность"]}'::jsonb,
    'Колебательный контур представляет собой электрическую цепь, состоящую из конденсатора и катушки индуктивности, соединенных в одно целое. Такая система способна генерировать колебания при наличии источника энергии или под действием внешних воздействий.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '45d6dd79-4e48-489b-b746-d6ea25ef4f66',
    'коленвал',
    'CONCEPT',
    '{"properties": ["состоит из рядов колец", "обеспечивает преобразование движений", "отвечает за рабочий ход двигателя", "минимизирует трение", "герметичность"]}'::jsonb,
    'Коленвал — это важнейший узел внутреннегоcombustion engine, отвечающий за преобразование вращательного движения в прямолинейное и передачу его поршням для выполнения рабочего хода. Он состоит из рядов колец, которые обеспечивают герметичность и минимизируют трение.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4b3a007b-0ae8-474c-9b6b-316e26104b65',
    'колодец',
    'CONCEPT',
    '{"properties": ["глубина", "диаметр", "материал стенок", "тип уплотнения"]}'::jsonb,
    'Колодец — это вертикальное отверстие, проникающее через почву и/или грунт до уровня воды или полезных ископаемых. Он служит для забора воды или других веществ.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '201c4a16-301b-47cf-b62a-917154747c06',
    'компрессор',
    'CONCEPT',
    '{"properties": ["类型", "压力比", "效率", "功率", "工作介质"]}'::jsonb,
    'Компрессор — это устройство, которое поднимает давление газа или жидкости путем сжатия. Он широко используется в различных промышленных и бытовых приложениях для передачи и хранения компактного энергетического ресурса.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5413680d-6b45-484e-8b6b-b955231b408e',
    'конденсатор',
    'CONCEPT',
    '{"properties": ["электрическое сопротивление", "ёмкость", "разрядное время", "максимальное напряжение"]}'::jsonb,
    'Конденсатор - это электрический компонент, который хранит и отдает заряд при изменении напряжения в цепи. Он состоит из двух проводников (полюсов), разделенных изолятором.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3818965d-8087-4fac-9698-fc5d431e1efb',
    'контакты',
    'CONCEPT',
    '{"properties": ["механизм соединения", "токопроводность", "устойчивость к износу", "температурный диапазон"]}'::jsonb,
    'Контакты — это элементы электрической или электронной системы, предназначенные для передачи тока между различными частями устройства. Они обеспечивают механическое соединение и отсоединение проводников.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '44c4b8f6-922c-4260-a090-fe1c61693bc9',
    'костёр',
    'CONCEPT',
    '{"properties": ["горение", "высвобождение энергии в виде тепла и света", "требует наличия топлива", "необходимость присутствия кислорода", "изменение состояния вещества"]}'::jsonb,
    'Костёр — это технический узел, представляющий собой процесс горения материала с высвобождением тепла и света. Он состоит из топлива, кислорода и пламени, обеспечивающих термическую реакцию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '566e5336-c704-48f5-a8ad-8788027e5a7f',
    'котёл',
    'CONCEPT',
    '{"properties": ["Тип топлива", "Мощность", "Материал корпуса", "Эффективность", "Тип управления"]}'::jsonb,
    'Котёл — это устройство для нагрева воды или другого теплоносителя до определённой температуры. Оно может быть использовано в бытовых и промышленных целях, обеспечивая подачу тепла для отопления, горячего водоснабжения или других процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9c0e0063-b928-45fa-9907-308890d6fba3',
    'кочерга',
    'CONCEPT',
    '{"properties": ["простая конструкция", "высокая прочность", "длительный срок службы", "легкость монтажа"]}'::jsonb,
    'Кочерга — это простая техническая система, используемая для перемешивания или переворачивания материалов в различных промышленных процессах. Она состоит из металлического стержня с деревянной ручкой и применяется в кузнице, на металлургических заводах и других производственных предприятиях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '718e4884-d667-4c4a-8b6c-05e8c7c5f985',
    'крыльчатка',
    'CONCEPT',
    '{"properties": ["вращение лопастей", "эффективность передачи энергии", "приспособленность к различным типам потоков", "механическая прочность", "комплексная надежность"]}'::jsonb,
    'Крыльчатка — это тип турбины, состоящая из колеса с лопастями, которое вращается под действием потока жидкости или газа. Она используется для преобразования кинетической энергии потока в механическую энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ea348c4f-9fd7-44de-bdca-833aedba5afc',
    'кружка',
    'CONCEPT',
    '{"properties": ["замкнутость", "целостность", "цикличность"]}'::jsonb,
    'Кружок — это концептуальный узел, представляющий собой замкнутую геометрическую фигуру без начальной и конечной точки. Он используется в различных системах для обозначения цикличности или целостности процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '14825264-4f82-4c81-9221-35f56f02e1e4',
    'лампа',
    'CONCEPT',
    '{"properties": ["тип освещения", "эффективность энергопотребления", "температура цвета", "жизненный срок", "материалы"]}'::jsonb,
    'Лампа — это электрический источник света, преобразующий энергию электричества в свет и тепло. Она состоит из стеклянного колпака с нитью тонкого проводника (.filament) внутри.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c0c3b576-bc31-40cd-959b-48aa4206cdb7',
    'линза',
    'CONCEPT',
    '{"properties": ["преломляющая способность", "форма", "индекс преломления", "диоптрическая сила", "материал"]}'::jsonb,
    'Линза — это оптический элемент, который использует преломление света для формирования изображений или управления направлением лучей. Она может быть плоской, криволинейной или иметь сложную форму, в зависимости от назначения и требуемых характеристик.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0105cbed-1e18-4174-9911-6ae8d2b8a158',
    'лодка',
    'CONCEPT',
    '{"properties": ["材质", "尺寸和容量", "动力系统", "航行稳定性"]}'::jsonb,
    'Лодка — это водное судно, предназначенное для небольших расстояний и быстрого передвижения по воде. Она может быть различных типов и размеров, от легких надувных моделей до прочных деревянных или металлических катеров.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a7f854a8-e25c-49ff-9f09-78f688741f2a',
    'лопасть',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с лопасть',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0f9b07cd-392a-477d-bda3-66861fd0f95e',
    'лопатка',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с лопатка',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c9008e84-f677-4602-aeb7-72025befe5f2',
    'лыжи',
    'CONCEPT',
    '{"properties": ["длина", "ширина", "材质", "边沿设计", "固定点类型"]}'::jsonb,
    'Лыжи — это спортивный инвентарь для скольжения на снегу, состоящий из двух длинных плашек с креплениями для ног и специальных подошв. Они используются в различных зимних видах спорта, таких как лыжное спортивное катание, бег на лыжах и горные лыжи.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cf0f99af-db6e-4c94-afb2-57108428d148',
    'малое зеркало',
    'CONCEPT',
    '{"properties": ["几何形状", "焦距比", "尺寸比例", "材料特性", "表面精度"]}'::jsonb,
    'Малое зеркало — это уменьшенная копия крупного зеркала, используемая для концентрации и фокусировки света или других волновых полей. Оно применяется в различных областях, таких как оптика, радиотехника и ядерная физика.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5822c934-eb3f-4df0-a553-8af78ffd571b',
    'механическая нагрузка',
    'CONCEPT',
    '{"properties": ["类型", "方向", "大小", "作用点", "持续时间"]}'::jsonb,
    'Механическая нагрузка представляет собой силу, действующую на объект и вызывающую изменение его формы или размеров. Она может быть статической (не меняющейся со временем) или динамической (изменяющейся со временем).',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1331f49f-5e77-45f0-92c5-4260366bed52',
    'модулятор',
    'CONCEPT',
    '{"properties": ["输入信号", "输出信号", "调制方式", "带宽限制", "噪声抵抗能力"]}'::jsonb,
    'Модулятор — это устройство или алгоритм, который изменяет параметры сигнала в зависимости от входного сообщения для передачи информации. Он используется в различных системах связи и цифровой обработке сигналов для кодирования данных.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '761e0307-d280-4779-80e5-f2319c6cdcda',
    'нить накаливания',
    'CONCEPT',
    '{"properties": ["изготовлена из осмия или хрома", "высокая устойчивость к высоким температурам", "преобразует электричество в тепло и свет", "тонкая форма", "применяется в лампах накаливания"]}'::jsonb,
    'Нить накаливания — это тонкая проводящая нить, изготавливаемая обычно из осмия или хрома с добавлением других металлов для повышения прочности и устойчивости к высоким температурам. Она используется в лампах накаливания для преобразования электрической энергии в тепловую и световую энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '472c9ce0-0711-46a8-8fce-177f833feb24',
    'объектив',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с объектив',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'dfc4d0ae-ada1-4337-86ae-1f51545d9762',
    'обод',
    'CONCEPT',
    '{"properties": ["材质", "直径", "承载能力", "耐磨性", "气密性"]}'::jsonb,
    'Обод является основной частью колеса транспортного средства, обеспечивающей его контакт с поверхностью дороги. Он состоит из металлического или композитного корпуса с покрышкой и служит для передачи крутящего момента от атмосферных сил к подвеске.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4340d9dd-3053-44a5-ac5d-1e499f3774d7',
    'оперативная память',
    'CONCEPT',
    '{"properties": ["быстрое обращение", "переходная память", "не сохраняет данные при отключении питания", "высокая скорость передачи данных", "доступ к данным параллельный"]}'::jsonb,
    'Оперативная память — это временная память, используемая для хранения данных и инструкций, которые активно используются процессором в данный момент. Она обеспечивает быстрый доступ к информации и играет ключевую роль в производительности компьютера.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8ae8b45a-5b56-44a9-9f28-ff81ce632e9e',
    'отражатель',
    'CONCEPT',
    '{"properties": ["Отражает энергию определенного типа (свет, звук, радиоволны)", "Материал", "Угол отражения", "Эффективность отражения", "Габаритные размеры"]}'::jsonb,
    'Отражатель - это устройство или система, предназначенная для отражения света, звука или радиоволн. Оно может быть стационарным или манипулируемым и используется в различных приложениях, таких как освещение, звукозамедление или передача сигналов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '32b553cd-3f7d-441e-9f33-7b6f52fd9356',
    'очки',
    'CONCEPT',
    '{"properties": ["материал оправы", "типы линз (противоударные, антибликовые)", "вес", "комфортность ношения", "стильный дизайн"]}'::jsonb,
    'Очки представляют собой техническую систему, предназначенную для улучшения или коррекции зрения человека. Они состоят из линз и оправы, которые могут быть выполнены в различных материалах и дизайнах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e31399f3-59f8-4015-a983-235d70144ad2',
    'паровой двигатель',
    'CONCEPT',
    '{"properties": ["работа пара", "механическая передача", "тепловая эффективность", "объемный расход пара"]}'::jsonb,
    'Паровой двигатель — это тип двигателя, работающий на расширении пара для преодоления силового сопротивления. Он состоит из цилиндра, поршня и паровой котла, который нагревает воду до пара.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ffd63c0b-9464-4231-bb27-32a3021c8d2b',
    'патронник',
    'CONCEPT',
    '{"properties": ["дизайн для фиксации патрона", "компактность и прочность конструкции", "совместимость с различными типами патронов", "эффективность работы при выталкивании патрона", "простота обслуживания"]}'::jsonb,
    'Патронник — это механизм, предназначенный для размещения и фиксации патрона в оружейном стволе или другом подобном устройстве. Он обеспечивает надежное расположение патрона и управление процессами выталкивания его из ствола после стрельбы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e4b917cc-1e09-4a76-a61a-4699fd817f01',
    'педаль',
    'CONCEPT',
    '{"properties": ["механическое действие", "дизайн для удобства использования", "сопротивление", "材质耐久性", "可调节性"]}'::jsonb,
    'Педаль — это механический элемент, который используется для передачи движения или усилия от человека к механизму. Она может быть частью различных систем, таких как тормоза автомобиля, газовая педаль в автомобиле или педали на велосипеде.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '27341b1e-b40b-4ea3-bd8d-44afc6e61cb6',
    'первичный вал',
    'CONCEPT',
    '{"properties": ["передает крутящий момент", "постоянная скорость вращения", "приводит в движение другие механизмы", "интегрируется с двигателем", "обеспечивает точность передачи"]}'::jsonb,
    'Первичный вал является основным элементом механической системы, который передает крутящий момент от двигателя к другим механизмам или системам. Он обеспечивает постоянную скорость вращения и обычно используется для приведения в движение вторичных валов или других компонентов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0052abfd-bcbb-4fda-b0b8-46e66c29dc44',
    'печь',
    'CONCEPT',
    '{"properties": ["тип (открытая/закрытая)", "материал корпуса", "эффективность сгорания", "система дымоудаления", "способ обогрева"]}'::jsonb,
    'Печь — это устройство для сжигания топлива и преобразования тепловой энергии в тепло для обогрева помещений или приготовления пищи. Она может быть открытым или закрытым типом, иметь различные материалы корпуса и системы дымоудаления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bde28c23-49c7-4311-9cd8-ba07c285e63a',
    'пластинка с записью',
    'CONCEPT',
    '{"properties": ["材质", "磁性涂层", "数据存储方式", "读写能力", "耐用性"]}'::jsonb,
    'Пластинка с записью представляет собой физический носитель информации, состоящий из тонкой пластинки материала, покрытой слоем магнитного материала. На этом слое информация хранится в виде магнитных полей, которые могут быть изменены и прочитаны с помощью специального оборудования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4e2ed783-11f7-43f8-9dd8-3f8eab7ed473',
    'подающее устройство',
    'CONCEPT',
    '{"properties": ["功率控制", "频率稳定性", "调制能力", "环境适应性", "接口兼容性"]}'::jsonb,
    'Подающее устройство — это компонент системы связи, который преобразует электрические сигналы в радиоволны для передачи информации по воздуху или наоборот. Оно обеспечивает интерфейс между базовой станцией и антенной системой, управляя уровнем мощности и качеством сигнала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0d507162-bd60-47cc-acdd-313e7e01810c',
    'подзорная труба',
    'CONCEPT',
    '{"properties": ["具有放大功能", "包含两个透镜（物镜和目镜）", "提供清晰的远距离视角", "轻便且易于手持", "可调节焦距以适应不同观察需求"]}'::jsonb,
    'Подзорная труба — это оптическое устройство, предназначенное для увеличения видимого поля и улучшения качества зрения на удаленных объектах. Она состоит из двух линз:目视观察管是一种光学装置，用于放大视野并提高远距离物体的可见度。它通常由两个透镜组成：一个物镜和一个目镜。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'dc1c87d6-aab1-43ae-a634-e49088bda033',
    'подшипник',
    'CONCEPT',
    '{"properties": ["材质", "承载能力", "摩擦系数", "径向游隙", "润滑方式"]}'::jsonb,
    'Подшипник — это механизм, обеспечивающий скольжение или вращение одной части относительно другой с минимальным трением. Он состоит из внутреннего и внешнего кольца, роликов или шарикоподшипников.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9daa2e2d-e6c9-412c-b4ce-b1fc578edfd5',
    'полупроводник',
    'CONCEPT',
    '{"properties": ["介电常数适中", "可调带隙", "热敏性", "光敏性", "载流子浓度可控"]}'::jsonb,
    'Полупроводник — это материал сconductivity介于导体和绝缘体之间的半导体材料，其电子在一定条件下可以自由移动，从而具有良好的电学性能。这类材料广泛应用于制造晶体管、二极管和其他电子设备。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bd6d7f57-abce-4843-88d5-93174e44af4e',
    'поршень',
    'CONCEPT',
    '{"properties": ["прямолинейное движение", "соприкасающая поверхность", "масса и размеры", "упругие элементы (пружина)", "температурная стойкость"]}'::jsonb,
    'Поршень является ключевым компонентом внутреннего сгорания и некоторых типов компрессоров, перемещающимся взад-вперед в цилиндре под действием давления газов или жидкости, преобразуя их работу в механическую энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a13337bf-3565-44b4-acc0-6ddb7c2a5dcb',
    'преобразоратель тока',
    'CONCEPT',
    '{"properties": ["Пропорциональность", "Выходное напряжение/ток", "Устойчивость к перегрузкам", "Широта диапазона измерений"]}'::jsonb,
    'Преобразоратель тока — это устройство, которое преобразует входное электрическое напряжение в пропорциональное выходное напряжение или ток. Это позволяет измерять и контролировать токи различных величин без использования дорогостоящих измерительных приборов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5e2671a7-4a4d-4c51-9536-1ac7e4f5d322',
    'приёмник сигнала',
    'CONCEPT',
    '{"properties": ["频率范围", "灵敏度", "动态范围", "信噪比"]}'::jsonb,
    'Приёмник сигнала предназначен для接收信号并将其转换为可处理形式，广泛应用于通信、导航和遥感等领域。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a87d6455-6424-4522-8a6a-4c1a3b49359d',
    'приклад',
    'CONCEPT',
    '{"properties": ["интеграция систем", "масштабируемость", "гибкость конфигурации", "оптимизация процессов", "поддержка стандартов"]}'::jsonb,
    'Концептуальный узел «приклад» представляет собой интеграционную платформу для объединения различных технических систем и решений, обеспечивающую их взаимодействие и оптимизацию процессов. Он поддерживает гибкость и масштабируемость в реализации сложных проектов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f8c53841-a3f3-42dc-8a82-4c7c24e24f89',
    'принимающая антенна',
    'CONCEPT',
    '{"properties": ["频率范围", "增益", "方向性", "带宽"]}'::jsonb,
    'Принимающая антенна предназначена для接收和转换电磁波信号为可利用的电信号，以便进一步处理或传输。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4c63e373-6ee7-4015-b34a-2ee494dff84a',
    'принимающее устройство',
    'CONCEPT',
    '{"properties": ["сигнальная совместимость", "чувствительность", "надежность", "возможность настройки"]}'::jsonb,
    'Принимающее устройство является компонентом системы, предназначено для приема и обработки сигналов или данных из внешней среды. Оно может интегрироваться в различные технические системы для обеспечения связи между ними.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '08f84022-3d56-45e7-b1d7-dddb3fbd5b5a',
    'призма',
    'CONCEPT',
    '{"properties": ["几何形状", "平行的底面", "三角形侧面", "光学特性", "热管理功能"]}'::jsonb,
    'Призма — это геометрический объект, состоящий из двух или более параллельных плоскостей (баз), соединенных по краям сторонами треугольной формы. В инженерии призмы используются для оптических и тепловых фильтров, а также в различных устройствах для разделения или управления потоками света и тепла.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1f47f304-74b0-4525-99bb-867e3bfb351f',
    'прицел',
    'CONCEPT',
    '{"properties": ["光学放大", "准星或十字丝瞄准点", "可调节焦距", "环境适应性", "重量"]}'::jsonb,
    'Прицел — это устройство для точной наводки на цель, которое может быть механическим или оптическим. Оптический прицел позволяет увеличивать видимую область и точно фокусировать объекты на расстоянии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2c1e281c-abb1-4134-8f5a-994fbcdd2156',
    'провод',
    'CONCEPT',
    '{"properties": ["материал жилы", "изоляция", "截面面积", "电压等级", "弯曲半径"]}'::jsonb,
    'Провод является электрическим проводником, используемым для передачи электрического тока между различными компонентами электронных или электротехнических устройств. Он состоит из центрального жилы и изоляции, которая защищает обработку и предотвращает короткие замыкания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1f5e2b13-fb1c-45b1-ae84-4b55b829a7cf',
    'проводник дырок',
    'CONCEPT',
    '{"properties": ["Энергоэффективность", "Стабильная передача", "Высокая термостойкость", "Радиационная устойчивость"]}'::jsonb,
    'Проводник дырок представляет собой инновационную систему, предназначенную для эффективного переноса энергии или информации через пространственные разрывы или непрерывности. Она обеспечивает стабильное передачу данных или энергии даже в условиях высоких температур или радиации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5b7605e5-da86-47d3-ad0c-812724cd4337',
    'проводник электронов',
    'CONCEPT',
    '{"properties": ["导电性", "电阻率低", "载流子运输能力", "温度稳定性"]}'::jsonb,
    'Проводник электронов — это материал или устройство, которое обеспечивает движение электронов от источника питания к нагрузке, создавая ток. Примеры включают провода иSemiconductor materials.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f94b4184-5304-4a59-94f0-b31f2f86b5a9',
    'пропеллер',
    'CONCEPT',
    '{"properties": ["вращение", "лопасти", "эффективность тяги", "材质", "直径"]}'::jsonb,
    'Пропеллер — это устройство, предназначенное для создания тяги или вращательного движения за счет взаимодействия с воздухом или водой. Оно состоит из лопастей, которые вращаются вокруг оси и создают движение.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8edd0851-694d-4598-a743-0630117ca3c6',
    'пушка',
    'CONCEPT',
    '{"properties": ["ствол", "пороховой заряд", "система управления", " caliber (калибр)", "длина ствола"]}'::jsonb,
    'Пушка представляет собой устройство для выстрела снарядов или пуль. Она состоит из ствола, порохового заряда и системы управления, обеспечивающей точность стрельбы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b399aa59-a063-421c-b4a4-04ca4b3cc3bf',
    'рама',
    'CONCEPT',
    '{"properties": ["жесткость", "масса", "материал", "стойкость к деформациям", "геометрические размеры"]}'::jsonb,
    'Рама — это основная структурная часть системы, которая обеспечивает жесткость и поддержку других компонентов. Она может быть выполнена из различных материалов, таких как металл или пластик, в зависимости от требуемых характеристик и условий эксплуатации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1817e285-07c5-4de0-a9f6-2c9c62458fae',
    'рамка с опорным шпагатом',
    'CONCEPT',
    '{"properties": ["жесткость", "легкость", "прочность", "гибкость шпагата"]}'::jsonb,
    'Рамка с опорным шпагатом представляет собой конструкцию, использующую тонкий металлический шпагат для обеспечения жесткости и устойчивости рамы. Такая система позволяет создавать легкие, но прочные каркасы для различных приложений, таких как мебель или строительство.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '19d1e6e6-2743-482c-bc03-7b7d8cf041b1',
    'рамка с током',
    'CONCEPT',
    '{"properties": ["протекающий ток", "металлические проводники", "создание магнитного поля", "электрическая энергия", "магнитные свойства"]}'::jsonb,
    'Рамка с током представляет собой электрическую систему, где ток проходит через металлические проводники, создавая магнитное поле. Она используется для демонстрации и изучения физических законов электромагнетизма.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a8b7f84a-a358-42fc-b5e0-b382b20dfc44',
    'регистр AX',
    'CONCEPT',
    '{"properties": ["байтовая емкость", "быстрая запись/чтение", "поддержка параллельного доступа", "минимальные размеры"]}'::jsonb,
    'Регистр AX является элементом цифровой электроники и используется для хранения одного байта данных. Он обеспечивает быстрое чтение и запись информации, что делает его подходящим для различных систем управления и процессов обработки данных.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f2a6f35e-a910-45a6-b660-74ef964d852f',
    'регистр BX',
    'CONCEPT',
    '{"properties": ["bit存储能力", "时钟同步能力", "数据保持时间", "输入使能控制", "复位功能"]}'::jsonb,
    'Регистр BX является цифровым элементом, используемым для хранения и переноса битовой информации. Он обеспечивает временные данные хранение и может быть синхронизирован с системой посредством входного сигнала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4ed211ce-62a3-4e5a-9123-074d41f47bf5',
    'редуктор',
    'CONCEPT',
    '{"properties": ["减速比", "效率", "承载能力", "噪音水平", "结构类型"]}'::jsonb,
    'Редуктор — это механический или электрический узел, который используется для снижения скорости вращения входного вала и увеличения момента силы на выходном валу. Он состоит из двух зубчатых колес, которые передают энергию от одного к другому, обеспечивая при этом определенный коэффициент уменьшения скорости.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4208ed1b-991c-4370-ace7-a8284a70bad0',
    'резистор',
    'CONCEPT',
    '{"properties": ["сопротивление", "напряжение срабатывания", "температура эксплуатации", "мощность"]}'::jsonb,
    'Резистор — электрический компонент, который предназначен для ограничения тока или изменения напряжения в электрической цепи путем преобразования энергии в тепло. Он работает на основе принципа Ohm''a, согласно которому сопротивление резистора пропорционально отношению между напряжением и током.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '755c08fa-2e56-43ef-8682-af2b2f259bdf',
    'резьбовое соединение',
    'CONCEPT',
    '{"properties": ["герметичность", "прочность", "разъемность", "масштабируемость", "тип резьбы"]}'::jsonb,
    'Резьбовое соединение представляет собой метод соединения деталей с помощью резьбы, обеспечивающий герметичность и прочность соединения. Это тип соединения используется в различных отраслях инженерии для установки трубопроводов, механизмов и электротехнических конструкций.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3f002319-6b76-49ee-adde-5cfa4ca91bc7',
    'рельс',
    'CONCEPT',
    '{"properties": ["прочность", "гладкость поверхности", "стойкость к износу", "масса"]}'::jsonb,
    'Рельс — это металлический профиль, используемый для создания железнодорожных путей и других систем рельсового транспорта. Он обеспечивает стабильное движение поездов благодаря своей прочности и гладкости поверхности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '381c2505-7c39-4bb1-abea-ba36568236f1',
    'решатель',
    'CONCEPT',
    '{"properties": ["адаптивность", "эффективность", "гибкость", "интеграция"]}'::jsonb,
    'Решатель — это концептуальный узел системы, предназначенный для анализа и решения задач или проблем. Он может быть применен в различных контекстах, от простых математических вычислений до сложных интеллектуальных процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ced4ccd1-9816-4054-bc71-f49914d09d5a',
    'розетка',
    'CONCEPT',
    '{"properties": ["среда установки", "токовая нагрузка", "защита от перегрева", "типplug"]}'::jsonb,
    'Розетка — это устройство для подключения электроприборов и других потребителей электроэнергии к электросети. Она обеспечивает безопасное и удобное соединение, защищая от перегрузок и коротких замыканий.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8d287639-b99a-4001-ac44-bf1fd02ad19c',
    'ротор',
    'CONCEPT',
    '{"properties": ["вращение вокруг оси", "применение в электрических машинах", "поверхностная структура с лопастями", "энергетическое преобразование", "дизайн для оптимизации потока"]}'::jsonb,
    'Ротор — это цилиндрический или конический элемент, обычно имеющий несколько лопастей и вращающийся вокруг своей оси. Он используется в различных технических системах для преобразования энергии между тороидальным (круговым) и радиальным движениями.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'eda8d8ab-abc7-4199-af27-a42a0157db98',
    'руль',
    'CONCEPT',
    '{"properties": ["состоит из рулевой колонки и рулевого колеса", "обеспечивает управление направлением движения", "соединен с передними колесами через рулевые тяги", "позволяет изменять курс транспортного средства", "имеет различные типы (например, спортивные,Comfort)"]}'::jsonb,
    'Руль является основным механизмом управления направлением движения транспортного средства, обеспечивая водителю возможность поворачивать колеса для изменения курса. Он обычно состоит из рулевой колонки и рулевых колес, соединенных с передними колесами через рулевые тяги.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8f945b69-5f5e-477c-b653-8de7f97bdc0f',
    'рупор',
    'CONCEPT',
    '{"properties": ["形状", "材料", "直径", "方向性", "压力承受能力"]}'::jsonb,
    'Рупор — это конусообразный или цилиндрический элемент, используемый для усиления и направления потока жидкости или газа. Он может быть изготовлен из различных материалов в зависимости от условий эксплуатации и требований к прочности и коррозионной стойкости.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b8c1ab20-e35c-4af7-a18a-a7d6db238c7d',
    'ручка вращения вала',
    'CONCEPT',
    '{"properties": ["удобство использования", "точность контроля", "механизм блокировки", "прочность конструкции", "компактный размер"]}'::jsonb,
    'Ручка вращения вала используется для управления положением или скоростью вращения валов механизмов. Она обеспечивает удобный и точный контроль над вращательными движениями, что важно для различных индустриальных и бытовых приложений.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b71a0ef9-a8ef-4fe9-aad4-35da7010762b',
    'ручной фонарь',
    'CONCEPT',
    '{"properties": ["ручное действие", "портативность", "экстренное использование", "возможность работы от аккумулятора"]}'::jsonb,
    'Ручной фонарь — это портативный источник света, который работает от ручного механического действия или аккумулятора. Он часто используется в экстренных ситуациях или для освещения при отсутствии электричества.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'fc303346-1f93-4890-b9d3-ceae049aa96c',
    'рычаг',
    'CONCEPT',
    '{"properties": ["механическое устройство", "передача усилия", "закон Паркина", "увеличение или уменьшение силы"]}'::jsonb,
    'Рычаг — это механический узел, который используется для передачи усилия между двумя точками. Он работает на основе закона Паркина и позволяет увеличивать или уменьшать силу приложения за счет изменения расстояния от точки приложения к точке опоры.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cce8e0d6-655d-4569-8695-0170659eb0dc',
    'рычаг взвода',
    'CONCEPT',
    '{"properties": ["ручной доступ", "диспетчеризация", "простота использования", "механическое взаимодействие"]}'::jsonb,
    'Рычаг взвода — это механический элемент, предназначенный для ручного запуска или активации устройства. Он обычно включает рычажок или кнопку, которую нужно нажать или повернуть для выполнения определенной функции.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5749495b-2688-4103-9766-29399c961899',
    'самовар',
    'CONCEPT',
    '{"properties": ["金属外壳", "加热功能", "水位指示器", "蒸汽排放管"]}'::jsonb,
    'Самовар — это устройство для кипячения воды, обычно используемое для приготовления чая. Оно состоит из металлического цилиндра с отверстием в верхней части и трубкой для выхода пара.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '197feca3-76f0-4723-9a89-03e162b1fe2b',
    'светочувствительный материал',
    'CONCEPT',
    '{"properties": ["изменение состояния под воздействием света", "преобразование световой энергии в электрические сигналы", "высокая чувствительность к свету", "возможность обратного действия (отключение при отсутствии света)", "широкий спектр применения"]}'::jsonb,
    'Светочувствительный материал — это специальный тип вещества, который изменяет свое состояние или свойства при воздействии света. Эти материалы широко используются в фотосенсорах, датчиках движения и других технических системах для преобразования световой энергии в электрические сигналы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'abb11954-d3a0-45b6-9d6c-8de1247da799',
    'свеча',
    'CONCEPT',
    '{"properties": ["состав", "форма", "горение", "эффективность", "время работы"]}'::jsonb,
    'Свеча — это устройство для преобразования химической энергии, содержащейся в топливе (обычно воске или paraffin), в свет и тепло. Она состоит из тела с отверстием для горения основания и может быть использована как источник освещения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ce95c8e5-94fb-4a93-999c-9cb5d0139298',
    'сепаратор',
    'CONCEPT',
    '{"properties": ["разделение компонентов", "эффективность сепарации", "температура работы", "давление работы", "материал изготовления"]}'::jsonb,
    'Сепаратор — это устройство для разделения смеси на компоненты с различными физическими или химическими свойствами, такие как газо-пылевые или жидкостные составы. Обычно используется в промышленных процессах для очистки и подготовки веществ к дальнейшей обработке.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5f46f1ae-3c08-40fe-bd41-c31a9bcdf5ff',
    'скамья',
    'CONCEPT',
    '{"properties": ["材质", "支撑结构", "座位数量", "设计风格"]}'::jsonb,
    'Скамья — это простая мебель, предназначенная для сидения. Она обычно состоит из двух или более подушек, расположенных на ножках или опорах и может быть выполнена в различных материалах и стилях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '473c79b4-8c7e-498f-a481-8def3a9e0257',
    'сопло',
    'CONCEPT',
    '{"properties": ["形状", "流速增加", "压力降低", "温度变化", "效率"]}'::jsonb,
    'Сопло — это устройство, предназначенное для ускорения потока жидкости или газа путем сужения его профиля. Оно широко используется в различных инженерных системах, таких как турбины, ракеты и системы управления струей.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6294a32b-62e8-4770-9938-c49828790bb7',
    'сопло Лаваля',
    'CONCEPT',
    '{"properties": ["двойное сужение", "эффективность ускорения потока", "простота конструкции", "широкое применение в различных отраслях"]}'::jsonb,
    'Сопло Лаваля — это тип сопла, которое используется для ускорения потока газов за счет его расширения. Оно состоит из трех частей: входного сужения, тела сопла и выходного расширения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1793b15e-0853-4258-8e71-d66a3cc7facc',
    'спусковой крючёк',
    'CONCEPT',
    '{"properties": ["触发电路或信号", "机械动作性", "可靠性", "触发条件"]}'::jsonb,
    'Спусковой крючок — это механический элемент, предназначенный для запуска процесса в технических системах. Он активизируется при определенном сигнале или условии и может быть использован для управления механизмами, электрическими цепями или другими системами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '77003fb8-6cbc-47b1-b007-ae35c8c5b91e',
    'статор',
    'CONCEPT',
    '{"properties": ["постоянная форма", "материалы", "обмотки", "количество фаз", "магнитные характеристики"]}'::jsonb,
    'Статор является неподвижной частью электрического мотора или генератора, который создает магнитное поле для приведения в движение трансформируемой части (ротора). Он обычно состоит из обмоток, которые подключаются к источнику питания и обеспечивают переменное или постоянное магнитное поле.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '49ebe049-8031-473d-88da-07536e940b58',
    'ствол',
    'CONCEPT',
    '{"properties": ["прочность", "длина", "диаметр", "материал"]}'::jsonb,
    'Ствол является ключевым элементом технических систем, который обеспечивает прямое передвижение или переносимость нагрузок. Он обычно выполнен из прочных материалов и имеет форму цилиндра с определенной длиной и диаметром для эффективного выполнения своей функции.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '955b6dbf-62d4-4580-9497-3506aa3c5b64',
    'сток',
    'CONCEPT',
    '{"properties": ["направление потока", "материал изготовления", "пропускная способность", "защита от обратного течения"]}'::jsonb,
    'Сток - это система или канал, предназначенный для отвода жидкости, газа или твердых частиц из оборудования или помещения. Он может быть использован в различных инженерных системах, таких как канализация, системы отопления и вентиляции, а также в промышленных процессах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9176fd07-be29-4169-9386-d6ebe69786fd',
    'стол',
    'CONCEPT',
    '{"properties": ["材质", "高度", "承重能力", "表面处理"]}'::jsonb,
    'Стол представляет собойHorizontal surface designed to support objects or serve as a workspace, typically made of wood, metal, glass, or other materials. It is commonly used in various settings such as homes, offices, and workshops.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'be2f2126-0f62-4441-83ac-439522158d07',
    'строение',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с строение',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1e02b823-84e1-4232-9ef2-6ea594157808',
    'сферическое зеркало',
    'CONCEPT',
    '{"properties": ["Форма сферическая", "Отражение света", "Потенциальное искажение изображения", "Пространственная концентрация света"]}'::jsonb,
    'Сферическое зеркало — это оптический элемент, имеющий форму сферы и используемый для отражения света. Оно создает изображение, которое может быть искаженным по сравнению с плоским зеркалом.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e2bbe553-1018-48aa-adf6-22b9f35d5c6f',
    'таз',
    'CONCEPT',
    '{"properties": ["высокая скорость передачи", "надежность", "компактный размер", "многофункциональность"]}'::jsonb,
    'Таз является концептуальным узлом системы, который предназначен для обработки и передачи данных между различными компонентами. Он обеспечивает высокую скорость передачи информации и надежность работы сети.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '50fda781-2931-4df2-9f19-93df2ce15739',
    'тёмная камера',
    'CONCEPT',
    '{"properties": ["высокая чувствительность к свету", "работа в темноте", "минимальное потребление энергии", "высокое разрешение", "адаптивная экспозиция"]}'::jsonb,
    'Темная камера — это система, предназначенная для работы в условиях полной или почти полной темноты без использования внешнего освещения. Она обеспечивает высокую чувствительность к свету и способна передавать четкие изображения даже при минимальном уровне освещенности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '893f65a2-2088-4d95-a9ad-cee554543e15',
    'тетива',
    'CONCEPT',
    '{"properties": ["предназначена для запуска стрел", "обеспечивает плавность движения", "минимизирует трение", "выдерживает высокие нагрузки"]}'::jsonb,
    'Тетива — это тонкая нить или лента, используемая для запуска стрел из луков. Она играет ключевую роль в процессе выстрела, обеспечивая плавное передвижение стрелы и минимизируя трение.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e66d58d2-e335-458e-b6a3-056935fc0517',
    'топка',
    'CONCEPT',
    '{"properties": ["температура горения", "эффективность сгорания", "максимальная мощность", "материалы конструкции", "система выделения дыма"]}'::jsonb,
    'Топка — это устройство для сжигания твердых, жидкого или газового топлива в системах отопления и энергетики. Она обеспечивает полное сгорание топлива и передачу тепла для нагрева воды или воздуха.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '525b1c6a-4744-4d5e-9fae-1943012d22e4',
    'топливный бак',
    'CONCEPT',
    '{"properties": ["容量", "材料", "密封性", "安全性"]}'::jsonb,
    'Топливный бак является компонентом транспортного средства или机械设备，用于储存燃料以供发动机使用。它设计有特定的容量和结构，确保安全、高效地存储和供应燃料。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8bd7e125-263e-4c56-ba4d-130038705d9f',
    'трансформатор',
    'CONCEPT',
    '{"properties": ["мощность", "напряжение входа", "напряжение выхода", "эффективность"]}'::jsonb,
    'Трансформатор — это электрическое устройство, которое используется для повышения или понижения напряжения в электрической цепи без изменения частоты. Он работает на основе магнитной индукции и состоит из двух или более катушек обмоток, связанных магнитным полем.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '46ec339a-1026-4016-aead-d7507a630ba3',
    'триод',
    'CONCEPT',
    '{"properties": ["трехполюсный", "может работать в режиме усиления", "может работать в режиме свитчинга", "используется для генерации высоких частот", "имеет низкую потерю энергии"]}'::jsonb,
    'Триод - это электронный транзистор с тремя полупроводниковыми regionами, используемый в различных приложениях, таких как управляющие устройства и генераторы высоких частот. Он обладает свойством однодренного транзистора и может работать в режиме усиления или свитчинга.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9cb6b782-6b15-44d5-873e-79aeeee0aad5',
    'трубка',
    'CONCEPT',
    '{"properties": ["材质", "内径/外径", "长度", "耐压等级", "连接方式"]}'::jsonb,
    'Трубка — это длинное отверстие с круглым, прямоугольным или другим сечением, используемое для транспортировки жидкостей, газов или тепла. Она может быть изготовлена из различных материалов, таких как сталь, пластик или керамика, и имеет различные размеры в зависимости от назначения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0787d681-127b-4990-bed0-bca440534cdb',
    'трубопровод',
    'CONCEPT',
    '{"properties": ["материал труб", "диаметр", "толщина стенки", "температурный диапазон"]}'::jsonb,
    'Трубопровод — это система труб, используемая для транспортировки различных веществ, таких как нефть, газ, вода или химические растворы. Трубопроводы обеспечивают надежную и эффективную доставку этих веществ по определенному маршруту.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '22e539cd-2025-46f5-bb43-8c5712b89fdb',
    'турбина',
    'CONCEPT',
    '{"properties": ["мощность", "скорость вращения", "эффективность", "температура входящих газов", "материалы корпуса"]}'::jsonb,
    'Турбина — это тип энергетического оборудования, которое преобразует потенциальную энергию твердого топлива или газа в механическую энергию с помощью высокоскоростного колеса, приводимого в движение горячими газами, выделяющимися при сгорании топлива.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5818ce7b-13ff-4b53-a8f3-84eac7be1d32',
    'увеличительное стекло',
    'CONCEPT',
    '{"properties": ["凸透镜结构", "正焦距特性", "放大功能", "透明材料制成", "适用于光学仪器"]}'::jsonb,
    'Увеличительное стекло — это оптический элемент, который используется для увеличения размера изображения объектов. Оно состоит из прозрачного материала с положительной фокусной силой и может быть выпуклым или линзовидным.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a445cd2b-2b6b-456d-8500-8f19994680ba',
    'уключина',
    'CONCEPT',
    '{"properties": ["надежность", "электропроводность", "температурный диапазон", "компактность"]}'::jsonb,
    'Уключина — это специализированный соединительный элемент, используемый для подключения различных технических систем и устройств. Она обеспечивает надежное физическое и электрическое соединение между компонентами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '413db690-dfde-4f4c-b6ea-90199715c9fb',
    'упругая боевая дуга',
    'CONCEPT',
    '{"properties": ["упругость", "прочность", "гибкость", "защита", "манипулятивность"]}'::jsonb,
    'Упругая боевая дуга представляет собой гибкую конструкцию, предназначенную для использования в оборонительных или атакующих целях. Она состоит из прочного материала с высокой упругостью и способна деформироваться под воздействием внешних сил, затем восстанавливая свою форму.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '16249be3-8966-4359-a7a0-bb71223c2d92',
    'усилитель',
    'CONCEPT',
    '{"properties": ["放大信号功率", "保持频率特性不变", "增益调节范围", "输入和输出阻抗匹配", "稳定性"]}'::jsonb,
    'Усилитель — это устройство или система, предназначенная для увеличения мощности сигнала без существенного изменения его частотного состава. Усиливающие устройства могут использоваться в различных областях, включая радиоэлектронику, звуковую технику и оптическую связь.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '876fbac1-c184-4980-bd20-e80fa79bba2b',
    'факел',
    'CONCEPT',
    '{"properties": ["горение топлива", "выделение света и тепла", "простота конструкции", "мобильность"]}'::jsonb,
    'Факел — это устройство, предназначенное для выделения света и тепла путем горения топлива. Обычно он состоит из стержня или ручки с навесным кольцом, в котором находится горючее.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '757ae819-e7c6-49d5-9276-d4e7e3a94b74',
    'фильр',
    'CONCEPT',
    '{"properties": ["类型", "过滤机制", "应用领域", "材料耐久性", "操作压力"]}'::jsonb,
    'Фильтр — это устройство или система, предназначенная для отбора определенных компонентов из смеси или потока на основе их физических или химических свойств. Фильтры широко используются в различных отраслях для очистки жидкостей и газов, а также для разделения веществ.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8e392004-9e3f-487d-9990-31aae20315d4',
    'форсунка',
    'CONCEPT',
    '{"properties": ["высокое давление", "регулируемый поток", "точное распыление", "материал корпуса"]}'::jsonb,
    'Форсунка — это устройство, предназначенное для распыления жидкого топлива под высоким давлением с целью обеспечения оптимальной инъекции топлива в двигатель внутреннегоcombustion. Она играет ключевую роль в системе питания двигателя и влияет на его эффективность и производительность.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3846cf21-f2c2-4ccb-8f20-ebf15cb2d43f',
    'центрифуга',
    'CONCEPT',
    '{"properties": ["высокая центробежная сила", "вращение вокруг оси", "разделение по плотности", "температурный контроль", "скорость вращения"]}'::jsonb,
    'Центрифуга — это оборудование, используемое для разделения смесей по плотности путем создания высокой центробежной силы. Она состоит из вращающегося контейнера, который поворачивается вокруг вертикальной оси.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8daf628c-0cee-4e5c-86d0-d21f28ddf1e2',
    'цепь',
    'CONCEPT',
    '{"properties": ["связанность элементов", "передача энергии", "механизм соединения", "предельная нагрузка", "эфективность передачи"]}'::jsonb,
    'Цепь представляет собой последовательность связанных между собой элементов, которые работают вместе для передачи или преобразования энергии. Она может быть физической, как в механических системах, или абстрактной, как в информационных технологиях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e39ee47f-bd85-40ac-8183-5f7db70d8af8',
    'цилиндр',
    'CONCEPT',
    '{"properties": ["形状", "内部或外部螺纹", "直线运动转换", "机械部件", "用于控制和传动"]}'::jsonb,
    'Цилиндр представляет собой механический элемент с внутренней или внешней резьбой, используемый для преобразования винтового движения в прямолинейное или наоборот. Он может быть использован как в механизмах, так и в системах управления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bf8c3060-2bc0-4b9b-9779-2ddde3443edc',
    'цоколь',
    'CONCEPT',
    '{"properties": ["устойчивость к нагрузкам", "защита от влаги", "теплоизоляция", "механическая прочность"]}'::jsonb,
    'Цоколь является основанием здания или конструкции, обеспечивающим его устойчивость и связь с почвой. Он выполняет функции защиты от влаги, теплоизоляции и механических воздействий.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7d9c069d-f960-4525-b4b8-0c4c2fb3798e',
    'чайник',
    'CONCEPT',
    '{"properties": ["нагревание воды", "электрический или газовый источник энергии", "температурный регулятор", "защитные функции безопасности"]}'::jsonb,
    'Чайник — это техническое устройство, предназначенное для нагревания воды до кипения. Обычно он включает элементы для нагрева и контроля температуры.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '288daefa-189f-4297-bb13-a9999115952e',
    'челнок',
    'CONCEPT',
    '{"properties": ["малый размер", "частые остановки", "автономность", "специализированный маршрут", "интеграция с другими видами транспорта"]}'::jsonb,
    'Челнок — это небольшой автономный транспортный объект, предназначенный для перемещения людей или грузов по определенному маршруту с частыми остановками. Он обычно используется в системах общественного транспорта и может быть интегрирован в городские сети.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f7977911-06a0-4a54-a4da-a691cafa6a60',
    'шарик',
    'CONCEPT',
    '{"properties": ["材质", "直径", "表面处理", "滚动接触特性"]}'::jsonb,
    'Шарик представляет собой сферический элемент, обычно изготовленный из металла или пластика, который используется в различных технических системах для обеспечения скольжения и уменьшения трения. Шарики могут быть интегрированы в подшипники, рулонные шариковые подшипники и другие механизмы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4a0ee1d8-9c77-46a6-a2fa-10dca1a4c25b',
    'шатун',
    'CONCEPT',
    '{"properties": ["превращает вращательное движение в прямолинейное", "состоит из двух конусных частей", "обеспечивает связь между поршнем и коленвалом", "имеет высокую устойчивость к износу", "работает при больших нагрузках"]}'::jsonb,
    'Шатун - это механический элемент, который преобразует вращательное движение в прямолинейное или наоборот. Он обычно используется в двигателях внутреннего сгорания и других системах, где требуется перевод энергии из вращения в линейное движение.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '83054327-8111-48b8-9b3d-82429a659fe6',
    'шестерня',
    'CONCEPT',
    '{"properties": ["齿数", "模数", "压力角", "材料"]}'::jsonb,
    'Шестерня — это зубчатый механизм, который используется для передачи механической энергии и изменения скорости вращения. Она состоит из ряда зубьев, расположенных на цилиндрической или конической поверхности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8c9542c9-8ab2-4bf1-b308-5b583a57225d',
    'шкаф',
    'CONCEPT',
    '{"properties": ["материал", "размеры", "функциональность", "защита", "доступ"]}'::jsonb,
    'Шкаф — это закрытая или открытая конструкция, предназначенная для хранения различных предметов и механизмов. Он может быть изготовлен из различных материалов, таких как металл, дерево или пластик.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6365a484-5367-427e-abba-c5ec2565716f',
    'электродвигатель',
    'CONCEPT',
    '{"properties": ["мощность", "эффективность", "скорость вращения", "тип полярности", "класс защиты"]}'::jsonb,
    'Электродвигатель — это устройство, преобразующее электрическую энергию в механическую работу. Он состоит из статора и ротора, где магнитное поле статора взаимодействует с магнитным полем ротора для генерации тока и последующего движения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '13eadea5-1b81-4f6b-933c-67870cdbdd2d',
    'электронно-лучевая трубка',
    'CONCEPT',
    '{"properties": ["Ускорение электронов", "Фокусировка электронного потока", "Преобразование электронных сигналов в свет", "Высокая яркость и контрастность изображения", "Высокая скорость отклика"]}'::jsonb,
    'Электронно-лучевая трубка (ЭЛТ) — это устройство, используемое для проецирования изображений на экране монитора или телевизора. Она состоит из источника электронов, ускорителя и фокусировщика этих электронов, а также системы детекции света, которая преобразует электронные сигналы в видимое изображение.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3d78dde3-1287-4332-957c-1c77016179d1',
    'ядро',
    'CONCEPT',
    '{"properties": ["целостность системы", "управление подчиненными узлами", "основные функции системы", "координация действий", "стабильность работы"]}'::jsonb,
    'Ядро концептуального узла представляет собой центральную компоненту, отвечающую за основные функции и управление другими элементами системы. Оно обеспечивает структурную целостность и координацию действий всех подчиненных узлов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3788065b-ef4c-4752-96d4-1b1f78582378',
    'ящик',
    'CONCEPT',
    '{"properties": ["технический компонент"]}'::jsonb,
    'Концептуальный узел, связанный с ящик',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);

COMMIT;
