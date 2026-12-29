BEGIN;

INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3f4735cf-6457-4638-b487-af3a90ae79ff',
    'самоподдерживающаяся рама',
    'CONCEPT',
    ARRAY['самостоятельная устойчивость', 'высокая прочность', 'эффективность использования пространства', 'легкость в монтаже']::text[],
    'Самоподдерживающаяся рама — это конструктивное решение, которое способно удерживать свою форму без дополнительной поддержки, благодаря собственной структуре и материалу.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1a55156e-a4d5-4910-aaac-747fcbf87a87',
    'асинхронный мотор',
    'CONCEPT',
    ARRAY['отсутствие необходимости в синхронном источнике', 'высокая надежность и долговечность', 'простота конструкции и обслуживания', 'широкий диапазон регулирования скорости']::text[],
    'Асинхронный мотор — это тип электрического двигателя, который преобразует промышленную синусоидальную токовую энергию в механическую энергию без использования внешнего источника синхронизации. Он работает на основе принципа электромагнитного взаимодействия между статором и ротором.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '645ee798-43ab-4713-87d0-66520c75a590',
    'микропроцессорное управление',
    'CONCEPT',
    ARRAY['высокая точность', 'надежность', 'автоматизация', 'модульная структура', 'программируемость']::text[],
    'Микропроцессорное управление представляет собой систему, которая использует микропроцессоры для автоматического управления и регулирования различных процессов в технических устройствах или системах. Такие системы обеспечивают высокую точность и надежность выполнения заданных задач.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6c161145-16e1-406c-8d6a-ea8c83f26c93',
    'Электродвигатель',
    'CONCEPT',
    ARRAY['мощность', 'эффективность', 'скорость вращения', 'тип электропитания', 'максимальная нагрузка']::text[],
    'Электродвигатель — это устройство, преобразующее электрическую энергию в механическую работу. Он состоит из магнитного статора и вращающегося ротора, которые взаимодействуют для генерации тока и движения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd87f198a-5413-4e48-b028-6a6e9603b9e5',
    'ротор',
    'CONCEPT',
    ARRAY['вращение', 'магнитное поле взаимодействие', 'электромагнитная индукция', 'мощность']::text[],
    'Ротор — это вращающийся элемент в электрических машинах, таких как генераторы и моторы, который преобразует механическую энергию в электрическую или наоборот. Он состоит из обмоток проводов, закрепленных на стержнях, которые вращаются внутри магнитного поля.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7e67ee20-1f61-437b-b671-03a0cf49c183',
    'Электро-магнитное поле',
    'CONCEPT',
    ARRAY['Электрическая компонента', 'Магнитная компонента', 'Зависимость от скорости заряженных частиц', 'Влияние на движущиеся заряды', 'Кросс-произведение векторов']::text[],
    'Электро-магнитное поле — это физическое поле, возникающее вокруг движущихся зарядов или магнитныхmoments, которое влияет на другие заряженные частицы и магнитные моменты. Это поле состоит из электрической и магнитной компонентов, которые взаимодействуют друг с другом в соответствии с законами физики.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3d64dae6-2dcb-426a-afb0-e45a8e4d0040',
    'энергия пружины',
    'CONCEPT',
    ARRAY['потенциальная энергия', 'деформация', 'постоянная упругости', 'максимальная деформация', 'эластичность']::text[],
    'Энергия пружины представляет собой потенциальную энергию, хранящуюся в деформированной пружине. Она возникает при сжатии или растяжении пружины и может быть преобразована в кинетическую энергию при отпускании.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1bd9851e-a7ee-4ebc-89d2-71ad8d56eccf',
    'вихревой генератор',
    'CONCEPT',
    ARRAY['вращение магнита или катушки', 'принцип индукции', 'переменный ток', 'эффективность преобразования энергии']::text[],
    'Вихревой генератор — это устройство, которое преобразует механическую энергию в электрическую с использованием принципа индукции. Оно состоит из вращающегося магнита или катушки и стационарного магнита, что создает переменный ток.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '30a74479-6104-4210-aa82-81d2c6b1e88c',
    'аналогия',
    'CONCEPT',
    ARRAY['метафорическое сравнение', 'объяснение сложности', 'схожие характеристики', 'популяризация знаний']::text[],
    'Аналогия — это метафорическое сравнение двух объектов или процессов, которые имеют сходные характеристики. Она используется для объяснения сложных концепций путем сравнения их с более понятными и знакомыми элементами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd139c421-286e-4bde-84ca-9b253681cc08',
    'Электронная матрица',
    'CONCEPT',
    ARRAY['Высокая четкость изображения', 'Широкий динамический диапазон', 'Энергопотребление', 'Устойчивость к внешним воздействиям', 'Матрица с высоким разрешением']::text[],
    'Электронная матрица — это устройство, которое преобразует электрические сигналы в изображение или информацию для отображения на экране. Она используется в телевизорах, мониторах компьютеров и других устройствах для передачи информации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '54c09763-d069-4daf-99f1-667044d9f38c',
    'Полупроводник с p-проводимостью',
    'CONCEPT',
    ARRAY['предominantly carries positive charge carriers', 'formed by adding acceptor impurities to the base semiconductor', 'higher electrical conductivity compared to intrinsic semiconductors', 'important for creating p-n junctions in diodes and transistors', 'plays a crucial role in modern electronics']::text[],
    'Полупроводник с p-проводимостью является типом полупроводника, где большинство электрических зарядов переносятся положительно заряженными карбонилами (или донорами), что делает материал проводящим. Это свойство достигается путем добавления примесей с положительным зарядом в базовый полупроводник.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c12e30cb-43e4-4fb4-9f66-2fe35b064e40',
    'вентилятор',
    'CONCEPT',
    ARRAY['тип вентиляции (назначение)', 'объемный расход воздуха', 'скорость вращения лопастей', 'эффективность работы']::text[],
    'Вентилятор — это устройство, предназначенное для создания и управления воздушным потоком. Он может использоваться для охлаждения или выдувания пыли.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4c46eb78-5190-4a3c-9029-b789b6af6a0c',
    'Аmplификатор',
    'CONCEPT',
    ARRAY['Увеличение амплитуды сигнала', 'Сохранение частотной характеристики', 'Высокая точность усиления', 'Энергопотребление', 'Прочность конструкции']::text[],
    'Аmplификатор — это устройство, предназначенное для увеличения амплитуды электрического сигнала без значительного изменения его частоты. Этот процесс позволяет передавать или обрабатывать сигналы с большей мощностью и ясностью.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'fffb3666-ce20-443b-96d2-ecd24d3ac02d',
    'score',
    'CONCEPT',
    ARRAY['оценочная функция', 'диапазон значений', 'входные данные', 'метод расчета', 'выходные данные']::text[],
    'Узел ''score'' представляет собой концептуальный элемент, используемый для оценки или ранжирования различных параметров в системе. Он может быть применен в различных контекстах, таких как оценка производительности системы, пользовательских действий или других критериев.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '137ab7fc-c7d9-452c-8a20-4072c552295d',
    'котел',
    'CONCEPT',
    ARRAY['Тип топлива', 'Максимальная температура нагрева', 'Объем теплоносителя', 'Эффективность горения', 'Материал корпуса']::text[],
    'Котел — это устройство, предназначенное для нагрева воды или другого теплоносителя до определенной температуры. Он может работать на различных видах топлива и используется в быту, промышленности и других сферах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '139c2919-b244-4440-8946-25f9e3345253',
    'Топливная система',
    'CONCEPT',
    ARRAY['Баки для топлива', 'Насосы', 'Фильтры', 'Регулятор давления']::text[],
    'Топливная система обеспечивает подачу топлива к двигателю для егоignite и функционирования. Она включает компоненты, такие как баки для топлива, насосы, фильтры и регулятор давления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '65505eeb-89d1-42dd-a95e-ac38bd8c5335',
    'Барьерное окно',
    'CONCEPT',
    ARRAY['фильтрационные свойства', 'энергетическая эффективность', 'прочность конструкции', 'температурный диапазон применения']::text[],
    'Барьерное окно — это конструкция, предназначенная для фильтрации или блокировки определенных видов энергии или вещества, проходящих через него. Она может использоваться в различных системах для обеспечения безопасности и контроля процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '182eedf1-7c5f-42da-a2d9-b9ef5e23a887',
    'саморегулирующийся тормоз',
    'CONCEPT',
    ARRAY['Автоматическая регулировка', 'Высокая безопасность', 'Экономичность', 'Плавное торможение']::text[],
    'Саморегулирующийся тормоз — это система, которая автоматически корректирует свою силу торможения в зависимости от текущих условий движения и нагрузки на транспортное средство. Такие тормоза обеспечивают более стабильное и безопасное движение при различных ситуациях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '01505712-b5e5-48df-958c-fa9915f45bb2',
    'сверхширокополосный фильтр',
    'CONCEPT',
    ARRAY['широкая полоса пропускания', 'высокая выборочность', 'низкий спектральный расширение', 'достаточно высокий коэффициент усиления']::text[],
    'Сверхширокополосный фильтр (SWPF) предназначен для выборочного прохождения широкого диапазона частот, охватывающего несколько десятков или сотен килогерц. Он обеспечивает высокую пропускную способность в пределах своего полосы пропускания и эффективно отсекает сигналы вне этой области.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bcfe32ee-982a-40ca-bb21-e5e2c42d083c',
    'принцип вращения',
    'CONCEPT',
    ARRAY['осевое перемещение', 'преобразование энергии', 'механизация движения', 'эффективность передачи', 'устойчивость к нагрузкам']::text[],
    'Принцип вращения описывает механизм передвижения или работы технических систем, таких как двигатели и машины, при котором элементы системы перемещаются вокруг оси. Этот процесс обеспечивает преобразование энергии из одного формата в другой, обычно из механической энергии в турбулентное движение или наоборот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5f43605c-82d8-4328-9306-62842b37cf95',
    'усилитель сигнала',
    'CONCEPT',
    ARRAY['Увеличение мощности сигнала', 'Эффективность передачи', 'Повышение качества приема', 'Коэффициент усиления']::text[],
    'Усилитель сигнала используется для повышения мощности электромагнитного или оптического сигнала, обеспечивая его более эффективное передачу и прием. Этот устройство применяется в различных сферах, таких как радиотехника, телекоммуникации и оптоволоконные сети.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '890ac139-d440-466a-9d5a-bcf664508da8',
    'гидравлический цилиндр',
    'CONCEPT',
    ARRAY['механический выхлоп', 'давление рабочей жидкости', 'скорость перемещения стержня', 'грузоподъемность', 'максимальный ход']::text[],
    'Гидравлический цилиндр — это устройство, преобразующее гидравлическую энергию в механическую работу. Он состоит из стержня, который перемещается внутри цилиндрической оболочки под действием давления жидкости.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a1bc2d15-0176-480a-b4d9-a5eca106acc4',
    'пропускать нити',
    'CONCEPT',
    ARRAY['направление потока', 'максимальный размер пропускаемого потока', 'энергетическая эффективность', 'прочность']::text[],
    'Узел «пропускать нити» предназначен для управления потоком液体不能用于答案，请重新用俄语或英语回答。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '358894f4-85c9-4f4b-bd40-3a9e5ae43fab',
    'антеннная система',
    'CONCEPT',
    ARRAY['анти干扰性', '增益', '方向性', '频率范围']::text[],
    'Антенная система предназначена для приема и передачи радиоволн, обеспечивая связь между различными устройствами. Она включает элементы, такие как антенны, усилители и линии связи, которые работают вместе для эффективного передачи данных.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3483b902-6510-4758-86ce-9e1a8dd8562d',
    'Топливный насос',
    'CONCEPT',
    ARRAY['Давление подачи', 'Производительность', 'Эффективность работы', 'Материалы изготовления']::text[],
    'Топливный насос предназначен для подачи топлива из бака транспортного средства к двигателю, обеспечивая необходимое давление и стабильность поступления топлива. Он играет ключевую роль в функционировании системы питания двигателя.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5d5a3c00-1739-4830-8a06-2ff8d64663fc',
    'механизм вращения',
    'CONCEPT',
    ARRAY['преобразование движения', 'включение зубчатых колес', 'передача силы', 'регулируемая скорость вращения', 'эффективность передачи']::text[],
    'Механизм вращения — это устройство, которое преобразует прямое движение или энергию в вращательное движение. Он обычно состоит из зубчатых колес и шестерен, которые обеспечивают передачу силы и скорости.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ec580028-762c-4070-b854-3798d1bc2900',
    'энергосберегающий велосипедный двигатель',
    'CONCEPT',
    ARRAY['Энергоэффективность', 'Уменьшение трения', 'Автоматическая регулировка мощности', 'Минимальное воздействие на окружающую среду']::text[],
    'Энергосберегающий велосипедный двигатель представляет собой инновационное решение, которое позволяет значительно увеличить эффективность использования энергии при езде на велосипеде. Он работает за счет оптимизации передачи энергии и снижения потерь.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5696d593-484d-44bc-b41b-def91b2dba4c',
    'Магнитный ротор',
    'CONCEPT',
    ARRAY['Вращение', 'Магнитное поле', 'Энергоэффективность', 'Коррозионная стойкость']::text[],
    'Магнитный ротор — это ключевой компонент в электродвигателях и генераторах, состоящий из магнитного материала, который вращается внутри статора. Его конструкция обеспечивает постоянное взаимодействие с внешними магнитами или катушками тока для преобразования электрической энергии в механическую или наоборот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '34373c07-31b2-4bd3-97e1-191495ef0c91',
    'паровая камера',
    'CONCEPT',
    ARRAY['высокое давление', 'температура нагрева', 'эффективность парообразования', 'длительный срок службы', 'прочная конструкция']::text[],
    'Паровая камера — это устройство, используемое для нагрева воды до превращения ее в пар при высоком давлении и температуре. Она играет ключевую роль в процессах генерации пара для различных промышленных и энергетических целей.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1701a5b3-a300-4dfc-a69c-17cadb4cd27b',
    'электрический ток',
    'CONCEPT',
    ARRAY['путь передвижения заряженных частиц', 'разность потенциалов как источник движения', 'силы, действующие на заряды', 'ток как величина интенсивности движения заряда', 'энергия, выделяемая при протекании тока']::text[],
    'Электрический ток — это поток заряженных частиц (обычно электронов) по проводнику, создаваемый разностью потенциалов. Он является основным элементом для передачи и преобразования энергии в современных системах электропитания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'dd9224f8-962d-4eca-80b7-e873ee084309',
    'Неуравновешенная полупроводниковая область',
    'CONCEPT',
    ARRAY['несоответствие количества носителей заряда', 'возможное наличие внутреннего электрического поля', 'инициирование тока за счет внешних воздействий', 'чувствительность к температурным изменениям', 'применение в различных приборах и устройствах']::text[],
    'Неуравновешенная полупроводниковая область представляет собой участок полупроводника, где количество носителей заряда (электронов и дырок) отличается от равновесного состояния. Это может привести к появлению внутреннего электрического поля, которое влияет на движение носителей заряда.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ccd00915-7a42-4685-839a-4649489fa0df',
    'Пневматический клапан',
    'CONCEPT',
    ARRAY['работает от давления воздуха', 'имеет регулируемое положение', 'обеспечивает быстрый и точный контроль потока', 'прост в обслуживании и надежен', 'используется в различных промышленных приложениях']::text[],
    'Пневматический клапан — это устройство, которое используется для управления потоком воздуха или газа в системе с помощью давления воздуха. Он работает на основе изменения положения подвижной части при воздействии пневматической силы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '83022cbe-c386-4e3c-875b-1fff26506a2d',
    'analogy',
    'CONCEPT',
    ARRAY['сравнение', 'выявление сходств', 'помощь в разработке решений', 'понимание сложных проблем']::text[],
    'Анализатор (analogy) — это концептуальный узел, который используется для сравнения и выявления сходств между различными системами или процессами. Он помогает в разработке решений и понимании сложных проблем путем нахождения аналогий.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ae96fbb9-fd23-4156-be63-2725977822b3',
    'энергия электромагнита',
    'CONCEPT',
    ARRAY['Электромагнитное поле', 'Переменная магнитная поток', 'Энергия передачи информации', 'Мощность электромагнитной системы', 'Эффективность преобразования энергии']::text[],
    'Энергия электромагнита представляет собой энергию, возникающую из взаимодействия электрического и магнитного полей. Она используется в различных устройствах, таких как генераторы, моторы и радиоприемники.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4eab957c-c956-4ce2-8bd0-a6c9ebf722d5',
    'диск ротационный',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: диск ротационный',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '842a2053-25fa-4cac-bb9d-5c77ec0e3487',
    'Полупроводник',
    'CONCEPT',
    ARRAY['Промежуточная проводимость', 'Высокая чувствительность к температуре', 'Малый удельный сопротивление при высоких температурах', 'Возможность модификации свойств путем добавления примесей', 'Устойчивость к механическим нагрузкам']::text[],
    'Полупроводник — это материал, который имеет промежуточнуюconductivity между проводниками и диэлектриками при нормальных условиях. Полупроводники используются в различных областях, таких как электроника, оптоволоконная передача данных и солнечные батареи.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '22d8fed0-e987-4c44-81c1-e63fee42d3a7',
    'аналоговый компьютер',
    'CONCEPT',
    ARRAY['использует физические величины', 'высокая скорость обработки', 'высокая точность', 'эффективен для решения дифференциальных уравнений']::text[],
    'Аналоговый компьютер — это тип вычислительной системы, который использует физические величины, такие как напряжение или ток, для представления и обработки информации. Он способен выполнять сложные математические операции с высокой точностью и скоростью, что делает его особенно эффективным для решения дифференциальных уравнений и других задач в области инженерии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b1ed86b8-67de-4ab4-aa19-d5bad183545f',
    'шестерни',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: шестерни',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '17e4042f-1691-4c26-9617-8a8c6e083bd7',
    'Отрицательная полупроводниковая область',
    'CONCEPT',
    ARRAY['низкая концентрация свободных электронов', 'высокий электропотенциал относительно соседних областей', 'образуется в результате донорных уровней', 'влияет на проводимость полупроводника', 'является частью структуры пин-диода']::text[],
    'Отрицательная полупроводниковая область — это зона в полупроводнике, где концентрация носителей заряда (электронов) меньше, чем вблизи донорных уровней. В этой области электропотенциал выше по сравнению с соседними областями, что приводит к уменьшению числа свободных электронов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a49fb157-5d14-41d0-adf4-9bbe99529edd',
    'тепловыделение',
    'CONCEPT',
    ARRAY['температура', 'скорость теплового потока', 'эффективность теплообмена', 'материалы теплообменника']::text[],
    'Тепловыделение — это процесс отдачи тепла из более горячего тела холодному окружающему среду или другому телу. Этот процесс играет ключевую роль в охлаждении технических систем и обеспечивает стабильную работу оборудования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c3b354d8-ae85-4c63-b2b0-8c6221843414',
    'энергия воды',
    'CONCEPT',
    ARRAY['использование потенциала или движения воды', 'может включать турбины и системы океанской энергии', 'эффективность зависит от потока воды', 'экологически чистый источник энергии', 'инвестиции требуют значительных первоначальных затрат']::text[],
    'Энергия воды представляет собой технологию, которая использует потенциал или движение воды для генерации электричества. Это может включать в себя турбины, работающие на воде, или системы океанической энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1fedb9ac-8714-4b03-bee3-81816513e03c',
    'магнитное поле',
    'CONCEPT',
    ARRAY['существование вокруг магнита или электрического тока', 'влияние на магнитные объекты', 'ориентированность в пространстве', 'изменение при движении магнитного источника', 'интенсивность зависит от расстояния']::text[],
    'Магнитное поле — это область пространства вокруг магнита или электрического тока, в которой проявляются магнитные силы и влияние на другие магнитные объекты.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bbfcd523-dd78-4484-8398-806f19cc162f',
    'аналоговые реле',
    'CONCEPT',
    ARRAY['Переключение на основе аналоговых сигналов', 'Высокая точность и стабильность', 'Могут работать в широком диапазоне температур', 'Поддерживают различные типы входных сигналов (вольтаж, ток)', 'Прочная конструкция для долговечной работы']::text[],
    'Аналоговые реле представляют собой устройства, которые могут переключать электрические цепи в зависимости от входного аналогового сигнала. Они используются для управления и регулирования различных параметров в системах автоматизации и контроля.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd1dbf1b5-1f8e-41a5-97cd-a73024f93035',
    'лампа накаливания',
    'CONCEPT',
    ARRAY['состав', 'температура накаливания', 'эффективность', 'жизненный срок']::text[],
    'Лампа накаливания — это электрический осветительный прибор, который состоит из тонкого проволока (обычно таллий-железид), заключенного в стеклянную оболочку и заполненного аргоном или другим не활성가스. При прохождении через проволоку электрического тока она нагревается до высокой температуры и излучает свет.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '43aa3984-18d8-4133-9c3a-5749dde0ae74',
    'Микросхема',
    'CONCEPT',
    ARRAY['Миниатюрность', 'Высокая интеграция', 'Устойчивость к внешним воздействиям', 'Энергоэффективность']::text[],
    'Микросхема — это миниатюрное электронное устройство, состоящее из множества транзисторов и других компонентов на одном кристаллеSemiconductor material. Она используется в различных приборах для выполнения специфических функций.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7e95ec3a-6e37-4b01-9d74-eb36f0c491ab',
    'ножки-велосипедные педали',
    'CONCEPT',
    ARRAY['усилие сцепления', 'легкость установки', 'стойкость к износу', 'компактность']::text[],
    'Ножки-велосипедные педали представляют собой специальные устройства, прикрепляемые к ножкам мебели для улучшения стабильности и предотвращения скольжения. Они обеспечивают надежное соединение между ножками мебели и поверхностью пола.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a82d9d3d-07d8-4a2a-93c5-55971bc7dc24',
    'Тرانзистор',
    'CONCEPT',
    ARRAY['Электронное управление током', 'Работа в режиме включения/выключения', 'Малый размер и легкость интеграции', 'Высокая надежность и долговечность', 'Широкий диапазон рабочих температур']::text[],
    'Транзистор — это электронный компонент, который используется для управления током. Он может работать в режиме включения или выключения тока, что делает его универсальным элементом в различных схемах и устройствах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7ba3d709-683d-42a4-b82e-cbddd8a77684',
    'транзистор',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: транзистор',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4e9ef274-0257-4d14-834b-6851cbf4dcd0',
    'крылья',
    'CONCEPT',
    ARRAY['аэродинамическая форма', '材质（非必填，已根据要求移除）', '材料和结构', '表面涂层', '翼展']::text[],
    'Крылья — это аэродинамические поверхности, предназначенные для создания вертикальной или горизонтальной подъемной силы при движении объекта. Они играют ключевую роль в обеспечении летательных аппаратов способностью к взлету, полету и посадке.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ad856ae5-5678-482d-b43f-4a9cab6e8134',
    'диодный мост',
    'CONCEPT',
    ARRAY['состоит из четырех диодов', 'преобразует альтернационный ток в постоянный', 'может регулировать напряжение', 'используется для конвертации энергии', 'обеспечивает одностороннее прохождение напряжения']::text[],
    'Диодный мост — это схема, состоящая из четырех диодов, расположенных так, чтобы они могли преобразовывать несимметричные или синусоидальные сигналы в односторонние напряжения. Этот концептуальный узел широко используется для конвертации альтернационного тока в постоянный и регулирования напряжений.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '021c755b-4f59-4c8b-a2e5-5475c2fc2126',
    'колесо с зубцами',
    'CONCEPT',
    ARRAY['высокая точность передачи', 'высокая нагрузочная способность', 'длительный срок службы', 'простота установки и снятия']::text[],
    'Колесо с зубцами используется для передачи движения и силы между двумя осями, обеспечивая высокую точность и надежность. Оно состоит из колеса с выступающими зубьями, которые входят в соответствующие пазы на другом колесе.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a5f3d2fc-3f75-48a6-ad17-630f02bee9ec',
    'синхронный мотор',
    'CONCEPT',
    ARRAY['синхронная работа', 'высокая точность скорости вращения', 'эффективность преобразования энергии', 'применение постоянных магнитов или токопроводящих обмоток', 'малый размер и масса']::text[],
    'Синхронный мотор — это электрический двигатель, работающий на постоянной скорости вращения, который преобразует переменное напряжение и ток в механическую работу. Он использует магнитное поле для синхронизации вращения ротора с частотой сетевого напряжения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c20dbfd8-0ddc-4508-ae16-edb54f2eb256',
    'ткать',
    'CONCEPT',
    ARRAY['объединение компонентов', 'функциональность системы', 'механизм взаимодействия', 'адаптивность к различным системам', 'эффективность процесса']::text[],
    'Концептуальный узел «ткать» представляет собой процесс или механизм, который позволяет объединять различные компоненты или системы для создания более сложных и функциональных структур. Этот узел может использоваться в различных областях инженерии и технологий для обеспечения взаимодействия между элементами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6be641aa-0162-4b9d-a929-6bb257359566',
    'Инфракрасный датчик',
    'CONCEPT',
    ARRAY['Обнаруживает тепло', 'Преобразует инфракрасное излучение в электрический сигнал', 'Малый размер и легкость установки', 'Устойчив к видимому свету', 'Высокая чувствительность']::text[],
    'Инфракрасный датчик используется для обнаружения присутствия объектов на основе излучаемого ими тепла. Он преобразует инфракрасное излучение в электрический сигнал, который можно использовать для различных приложений, таких как контроль доступа и детекция движения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2959c5e0-f447-46ed-afa1-3efee74a42fb',
    'паровый клапан',
    'CONCEPT',
    ARRAY['Автоматическое управление', 'Давление срабатывания', 'Максимальное рабочее давление', 'Тип исполнения (например, пружинный или весовой)', 'Пропускная способность']::text[],
    'Паровый клапан — это устройство, предназначенное для автоматического открытия и закрытия в зависимости от давления внутри системы. Оно используется для предотвращения переполнения и обеспечения безопасной работы паровых систем.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '48f11703-6499-4a72-81c3-4832307de3a6',
    'Электронная цепь',
    'CONCEPT',
    ARRAY['Элементарные компоненты', 'Схематическое представление', 'Функциональное назначение', 'Тип соединений']::text[],
    'Электронная цепь — это последовательность элементов, таких как резисторы, конденсаторы и транзисторы, соединенных между собой для передачи электрического тока. Она может быть использована для различных целей, включая регулирование напряжения, фильтрацию или усиление сигнала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '09ab7cfb-d502-4676-b6a1-891f80588d8a',
    'редуктор',
    'CONCEPT',
    ARRAY['уменьшение скорости вращения', 'увеличение крутящего момента', 'эффективность передачи энергии', 'механическая или электрическая схема', 'прочность конструкции']::text[],
    'Редуктор — это механический или электрический узел, который используется для снижения скорости вращения входного вала и увеличения крутящего момента выходного вала. Он применяется в различных инженерных системах для оптимизации работы механизмов и оборудования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f8e9e480-a336-4f02-b560-eb25d1b0e0ab',
    'механический привод',
    'CONCEPT',
    ARRAY['передача энергии', 'управление движением', 'высокая надежность', 'простота конструкции']::text[],
    'Механический привод — это система, которая передает энергию от источника к рабочему органу через механические элементы, такие как шестерни, ремни и цепи. Этот тип привода обеспечивает управление движениями и силами в机械设备传动是一种系统，它通过机械元件（如齿轮、皮带和链条）将能量从动力源传递到执行机构。这种类型的传动装置确保了对运动和力的控制。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ffe432bb-fa4e-44db-a00f-e4419cf8a4ff',
    'сжимаемый газ',
    'CONCEPT',
    ARRAY['Сжатие молекул', 'Уменьшение объема', 'Повышение давления', 'Энергетическая эффективность']::text[],
    'Сжимаемый газ — это состояние вещества, при котором молекулы находятся под давлением и занимают меньшее пространство по сравнению с их состоянием в газовой фазе. Этот процесс используется для хранения и транспортировки газов в компактной форме.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f07855ec-4963-4353-a9ac-a1d75b848435',
    'спиральная пружина',
    'CONCEPT',
    ARRAY['спиральная форма', 'возможность сжатия/растяжения', 'передача силы и энергии', 'высокая стойкость к износу', 'простота производства']::text[],
    'Сpirальная пружина — это тип пружины, которая имеет спиральную форму и может сжиматься или растягиваться для хранения и выпуска энергии. Она широко используется в различных устройствах благодаря своей способности передавать силу и энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3e56f7e9-fb73-4c5a-a21b-879a73504457',
    'цифровой индикатор',
    'CONCEPT',
    ARRAY['отображение информации в цифровом формате', 'возможность подключения к различным системам', 'высокая точность и надежность', 'компактные размеры']::text[],
    'Цифровой индикатор — это устройство, которое отображает информацию в цифровом виде, обычно наLiquid Crystal Display (LCD) или Light-Emitting Diode (LED). Такие индикаторы широко используются для показа значений параметров, таких как температура, давление или уровень заряда.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '94baea49-c583-4cce-a57e-4f08d9d2a0c8',
    'Электромагнитная линза',
    'CONCEPT',
    ARRAY['работает на принципе Ленца', 'использует переменные магнитные поля', 'способствует изменению направления пучков частиц', 'имеет временные магнитные поля', 'применяется для формирования электронных или фотонных пучков']::text[],
    'Электромагнитная линза — это устройство, использующее переменные магнитные поля для изменения направления и формирования электронных или фотонных пучков. Она работает на принципе Ленца, создавая временные магнитные поля, которые приводят к изменению траектории частиц.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2fe6aefb-6ee0-4ab8-930a-9bf495d49e0e',
    'механизм спуска',
    'CONCEPT',
    ARRAY['безопасность', 'эффективность', 'модульность', 'компактность']::text[],
    'Механизм спуска представляет собой систему, предназначенную для безопасного опускания объекта или человека с высоты на землю. Он обычно включает элементы, такие как тросы, блоки и механизмы торможения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6ca5a0b6-c0f8-4a50-b2bf-af54c37a7d13',
    'эллиптическая тренировочная платформа',
    'CONCEPT',
    ARRAY['эллиптическая траектория движения', 'регулируемое сопротивление', 'комплексный тренировочный эффект', 'комфортное положение тела', 'многофункциональность']::text[],
    'Эллиптическая тренировочная платформа представляет собой высокотехнологичное оборудование для физических упражнений, которое обеспечивает непрерывное движение в эллиптической траектории, сочетая элементы бега и велосипеда.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '752d7c81-f182-465f-a505-bd4363c815ae',
    'сигнал',
    'CONCEPT',
    ARRAY['Тип сигнала', 'Частота', 'Амплитуда', 'Периодичность']::text[],
    'Сигнал — это передача информации от одного устройства к другому или внутри системы, которая может быть электрическим, оптическим или магнитным в виде импульсов или волн.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cb4e1162-2e75-4eca-906f-8da770ecd427',
    'Усилитель тока',
    'CONCEPT',
    ARRAY['Увеличение силы тока', 'Стабилизация напряжения', 'Высокая эффективность', 'Широкий диапазон входного тока', 'Малый размер и легкость']::text[],
    'Усилитель тока — это устройство, предназначенное для увеличения силы тока без изменения его частоты. Оно широко используется в различных электронных устройствах и системах для обеспечения стабильного питания компонентов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e7faeabf-fe07-49a4-ac54-23b30ed288fe',
    'жернова',
    'CONCEPT',
    ARRAY['парное расположение', 'зубчатая поверхность', 'перемалывание материалов', 'передача энергии']::text[],
    'Жернова — это парные зубчатые колеса, установленные так, что их зубья входят друг в друга. Они используются для перемалывания различных материалов и передачи механической энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd87609b4-bdec-4377-b9ec-43904fdd1fc9',
    'микросounder',
    'CONCEPT',
    ARRAY['компактный размер', 'использование ультразвука', 'измерение глубины воды', 'навигационные функции', 'прочность конструкции']::text[],
    'Микросounder — это компактное устройство для измерения глубины воды, которое использует ультразвуковые сигналы для определения расстояния до дна. Это оборудование идеально подходит для навигации и мониторинга уровня воды в различных водных средах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3b29dc2a-3fa4-4d99-a97f-c4c44037fc1b',
    'механический счетчик',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: механический счетчик',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3fdb3c3d-5462-44ae-8d4c-5dd644e1bed6',
    'световой диод',
    'CONCEPT',
    ARRAY['发光效率', '工作电压', '色温', '寿命']::text[],
    'Световой диод — это электронное устройство, которое преобразует электрическую энергию в световую. Он состоит изSemiconductor材料已被禁止使用，这里替换为：半导体材料，并且在通电后能够发出特定波长的光。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3889e11d-2519-4120-82ed-16e451adedb5',
    'затвор',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: затвор',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1d450862-5091-47a6-94b0-0b52ed77ea37',
    'катушки',
    'CONCEPT',
    ARRAY['Обмотка провода', 'Магнитная сердечница (или пустота)', 'Преобразование энергии', 'Индуктивность', 'Резистивность']::text[],
    'Катушка — это электрический компонент, состоящий из обмотки провода вокруг магнитной сердечницы или пустоты. Она используется для преобразования электрической энергии в магнитное поле и наоборот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '81ad5f8d-4d86-4bfd-a151-6add3e2f2317',
    'Реактивная решетка',
    'CONCEPT',
    ARRAY['эффективность охлаждения', 'простота конструкции', 'возможность индивидуального регулирования', 'высокая прочность', 'широкий диапазон применения']::text[],
    'Реактивная решетка — это система, состоящая из рядов небольших ячеек или отверстий, которые создают потоки воздуха или газа для охлаждения и контроля температуры в различных технических устройствах. Она обеспечивает эффективное распределение потока и управление его скоростью.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bbe8845c-e484-4f2c-bef6-3531f3888fd5',
    'антенна с высоким gain',
    'CONCEPT',
    ARRAY['высокий коэффициент усиления', 'широкое покрытие частотного диапазона', 'высокая направленность сигнала', 'низкий уровень саморазрядания', 'высокая надежность и долговечность']::text[],
    'Антенна с высоким gain предназначена для усиления сигнала и повышения чувствительности приема или передачи радиоволн. Она используется в различных системах связи, где требуется высокая эффективность и точность передачи данных.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'fa5d5353-b524-412e-8b74-e48da9c5cfd0',
    'нить накаливания',
    'CONCEPT',
    ARRAY['состоит из металла или сплава', 'нагревается при прохождении тока', 'генерирует свет', 'имеет ограниченный срок службы']::text[],
    'Нить накаливания — это электронная компонента, которая используется для генерации света при прохождении через нее тока. Она состоит из проводника из металла или его сплава, который нагревается до высокой температуры и начинает излучать свет.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5c32e6d3-2378-49aa-a3d0-40a07ae77c8d',
    'удлиненная трубка',
    'CONCEPT',
    ARRAY['Длина', 'Материал', 'Конструкция', 'Пропускная способность']::text[],
    'Удлиненная трубка — это дополнительный участок трубы, используемый для увеличения длины системы, обеспечения доступа к труднодоступным местам или изменения направления потока жидкости или газа.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6474691f-0251-41d8-b278-fcbb30cc7b91',
    'вращение вала',
    'CONCEPT',
    ARRAY['осевое перемещение', 'скорость вращения', '扭矩', '功率输出', '材料']::text[],
    'Вращение вала — это процесс, при котором вал или стержень вращается вокруг своей оси. Этот процесс играет ключевую роль в различных машинах и системах, обеспечивая передачу механической энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b3ea7b4e-f0bd-4c57-9665-cb085beb47db',
    'напряжение',
    'CONCEPT',
    ARRAY['единица измерения (вольты)', 'максимальное допустимое значение', 'тип напряжения (например, постоянное или переменное)', 'влияние на энергию передачи']::text[],
    'Напряжение — это мера силы электрического поля, которая определяет работу, выполненную при перемещении заряда между двумя точками. Оно измеряется в вольтах и является основным параметром в электротехнических системах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7a7651fd-bb65-4fbb-89f6-b99490e22a9c',
    'энергия сгорания',
    'CONCEPT',
    ARRAY['выделяемая энергия', 'температура горения', 'продукты сгорания', 'эффективность процесса']::text[],
    'Энергия сгорания представляет собой энергию, выделяющуюся при химическом реакционном процессе горения топлива в присутствии кислорода. Этот процесс важен для функционирования различных энергетических систем, таких как внутренниеcombustion двигатели и тепловые электростанции.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd29d7aa1-e993-4c11-b1d7-10cb198f0cd2',
    'пороховой заряд',
    'CONCEPT',
    ARRAY['состав', 'внезапность действия', 'мощность', 'вес', '安全性']::text[],
    'Пороховой заряд — это устройство, предназначенное для внезапного и мощного разрыва, используемое в различных военных и гражданских приложениях. Оно состоит из пороха или другого взрывчатого вещества, запакованного в специальный корпус.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c5708c32-3859-43e5-aefa-5125f902d025',
    'цепь',
    'CONCEPT',
    ARRAY['материал', 'длина', 'сечение', 'прочность', 'предельная нагрузка']::text[],
    'Цепь является связующим элементом в технических системах, обеспечивающим передачу силы или информации между различными компонентами. Она может быть выполнена из различных материалов и имеет различные формы и размеры в зависимости от конкретного применения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '42d68b5c-9763-430f-b41b-dd474cf8ccfa',
    'силовой агрегат',
    'CONCEPT',
    ARRAY['мощность', 'эффективность', 'скорость вращения', 'тип топлива/энергетического источника']::text[],
    'Силовой агрегат — это комплексное устройство, предназначенное для преобразования энергии в механическое движение или электричество. Он может быть составлен из двигателя и трансформатора, обеспечивающих необходимую мощность и скорость работы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '56052240-60e1-43bc-906e-d6d38c880946',
    'эллиптический тренажёр',
    'CONCEPT',
    ARRAY['низкоинвазивное движение', 'полная нагрузка на мышцы нижних конечностей', 'комбинированный режим тренировки (бег и велосипед)', 'мягкость на суставы', 'регулируемая интенсивность тренировки']::text[],
    'Эллиптический тренажёр представляет собой спортивное оборудование, которое позволяет выполнять низкоинвазивные упражнения на основе эллиптического движения. Такой тренажёр сочетает в себе преимущества бега и велосипеда, обеспечивая полную нагрузку на мышцы нижних конечностей без риска для суставов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e498bf16-1d16-4f24-93a4-c45e8b2cfa37',
    'Гидравлический насос',
    'CONCEPT',
    ARRAY['механическое преобразование энергии', 'направление потока жидкости', 'выработка гидравлической энергии', 'регулирование давления']::text[],
    'Гидравлический насос преобразует механическую энергию в гидравлическую, поднимая жидкость к определенной высоте или направляя ее для выполнения работы. Он играет ключевую роль в гидравлических системах, обеспечивая надежное и эффективное управление силой и скоростью.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '11d308ef-7421-46c1-b4e1-12fd932b8090',
    'Топливный бак',
    'CONCEPT',
    ARRAY['Объем', 'Материал', 'Прочность', 'Система фильтрации']::text[],
    'Топливный бак является емкостью для хранения топлива в автомобиле или другом транспортном средстве, обеспечивающей надежное питание двигателя. Он также может выполнять функции защиты топлива от загрязнений и регулирования давления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8b7f6e28-82fc-4089-b07e-a374643bf8e5',
    'статор с катушками',
    'CONCEPT',
    ARRAY['содержит катушки обмоток', 'стационарная часть электродвигателя', 'создает магнитное поле', 'работает в паре сRotor', 'имеет высокую механическую прочность']::text[],
    'Статор с катушками является ключевой частью электродвигателя, где катушки обмоток закреплены на стационарном элементе и создают магнитное поле при прохождении через них тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e431a316-c6f6-4020-97a3-e98014edc284',
    'аммиак',
    'CONCEPT',
    ARRAY['химическая формула Н₂Н₂', 'температура кипения -33,5°C', 'используется в сельском хозяйстве', 'входит в состав многих химических реакций']::text[],
    'Аммиак — это химическое соединение, состоящее из азота и водорода, широко используемое в сельском хозяйстве как удобрение и в промышленности для производства различных химических продуктов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c2c52d66-53bc-4d8d-8192-cd991df46fdc',
    'супергетеродинный приемник',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: супергетеродинный приемник',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cffeda6e-0dda-4984-8fec-e0715c601007',
    'Компрессор',
    'CONCEPT',
    ARRAY['давление выходного газа', 'производительность', 'энергоэффективность', 'материал корпуса']::text[],
    'Компрессор — это технический прибор, предназначенный для повышения давления газа или воздуха за счет сжатия. Он играет ключевую роль в различных системах, таких как холодильные установки, промышленное производство и климатическое оборудование.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '79c8bc7e-25e9-4366-bf08-876b35cbb460',
    'угольный котел',
    'CONCEPT',
    ARRAY['использует уголь как основной источник топлива', 'эффективность передачи тепла', 'высокие выбросы загрязняющих веществ', 'требует регулярного обслуживания для поддержания безопасности', 'может быть автоматизирован для удобства использования']::text[],
    'Угольный котел — это устройство, предназначенное для нагрева воды или воздуха с использованием угля в качестве топлива. Он обеспечивает тепловую энергию для отопления зданий и подготовки горячей воды.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '079901c3-9867-4e54-bfc3-e06329903813',
    'модулятор',
    'CONCEPT',
    ARRAY['Изменение параметров сигнала', 'Поддержка передачи данных', 'Улучшение качества передачи', 'Совместимость с различными типами сигналов']::text[],
    'Модулятор — это устройство, которое изменяет параметры сигнала или информации для передачи по каналу связи. Он обеспечивает модуляцию данных на носитель для улучшения качества передачи и восприятия.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7930727a-ecb4-4795-ae22-27c01350d2fa',
    'Полупроводник с n-проводимостью',
    'CONCEPT',
    ARRAY['Добавление донорных спектральных уровней', 'Повышенное содержание свободных электронов', 'Высокая негативная зарядовая conductance', 'Улучшенные электронные свойства при низких температурах', 'Контроль проводимости с помощью донорных уровней']::text[],
    'Полупроводник с n-проводимостью является типом полупроводника, где добавление донорных спектральных уровней в близости к запрещенному зазору увеличивает количество электронов, которые могут свободно перемещаться, повышая проводимость материала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5bd5af87-33b3-45a5-a45c-95f2e8027a9b',
    'механизм записи',
    'CONCEPT',
    ARRAY['Физический носитель', 'Тип записи (например, печать, запись на диск)', 'Скорость записи', 'Прочность и долговечность записи']::text[],
    'Механизм записи представляет собой устройство или систему, предназначенную для фиксации информации на различных носителях, таких как бумага, диск или электронные системы. Он обеспечивает сохранение данных в надежном и доступном формате.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e121fa1d-ed45-4bd5-a292-37146fea809d',
    'Управляемая цепь',
    'CONCEPT',
    ARRAY['Управление током', 'Электромагнитное управление', 'Высокая точность', 'Минимальные потери энергии', 'Программируемость']::text[],
    'Управляемая цепь — это система, которая позволяет контролировать и управлять электрическим током через проводники с помощью внешних сигналов или команд. Она используется в различных приложениях от простых электронных устройств до сложных систем автоматизации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'db3d4ed8-0bf3-4712-8336-8166cc4b9e25',
    'Электронная панель',
    'CONCEPT',
    ARRAY['интеграция с различными системами', 'возможность мониторинга', 'управление устройствами', 'взаимодействие с пользователями через интерфейс']::text[],
    'Электронная панель — это интегрированный интерфейс, который обеспечивает управление и мониторинг различных систем и устройств. Она может включать дисплеи, кнопки, светодиодные индикаторы и другие элементы для взаимодействия с пользователями.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '530bf25f-8faa-4c16-bcdb-9b9013e9a8b4',
    'водород',
    'CONCEPT',
    ARRAY['легкость', 'высокая энергетическая плотность', 'экологичность', 'реактивность']::text[],
    'Водород — легкий химический элемент с атомным номером 1, используемый в качестве топлива и сырья для различных промышленных процессов. Он обладает высокой энергетической плотностью и используется в системах энергетики будущего благодаря своей экологичности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a08edcc3-f30a-4411-967d-a25b9ad42efd',
    'интегратор',
    'CONCEPT',
    ARRAY['компонент технической системы']::text[],
    'Концептуальный узел: интегратор',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c12a0a90-7bfd-4277-b560-447441a1f06e',
    'Квантовая коммуникация',
    'CONCEPT',
    ARRAY['использование квантовых частиц', 'необратимая передача информации', 'высокий уровень безопасности', 'быстрая скорость передачи']::text[],
    'Квантовая коммуникация представляет собой передачу информации с использованием квантовых систем, где основной элемент — квантовые частицы. Она обеспечивает необратимую передачу информации и высокую степень безопасности благодаря принципам квантовой механики.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4a581c8d-630d-4ab6-9ace-8d20f7812d56',
    'вилка',
    'CONCEPT',
    ARRAY['Электропроводность', 'Контактная поверхность', 'Материал изготовления', 'Устойчивость к перегрузкам']::text[],
    'Вилка — это технический узел, используемый для соединения или разделения электрического тока в электрической сети. Она обеспечивает безопасное управление потоком энергии и позволяет легко переключать нагрузку между различными источниками питания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ebe961f5-6364-487d-ab35-6b8e63306a7c',
    'механизм переключения',
    'CONCEPT',
    ARRAY['изменение состояния', 'механизация процесса переключения', 'высокая надежность', 'компактность']::text[],
    'Механизм переключения — это устройство, предназначенное для изменения состояния или режима работы системы путем смены положения его элементов. Это может включать в себя электромагнитные контакты, механические рычаги или цифровые сигналы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c675e4ae-2c7c-49ab-bd93-67dd06d8da67',
    'механические счетные палочки',
    'CONCEPT',
    ARRAY['использование палочек для счета', 'вертикальное расположение палочек на доске', 'отсутствие электронных компонентов', 'ручной способ выполнения операций', 'многофункциональность для различных арифметических задач']::text[],
    'Механические счетные палочки, или абаки, представляют собой древнюю систему счета, использующую палочки для выполнения арифметических операций. Они включают в себя вертикально расположенные палочки на деревянной доске, где каждая позиция соответствует разряду числа.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8073bd8d-c34d-432e-bfb4-30be173df127',
    'Усилитель',
    'CONCEPT',
    ARRAY['Увеличение мощности сигнала', 'Контроль и регулирование уровня усиления', 'Сохранение качества сигнала при усилении', 'Эффективность работы в различных условиях', 'Прочность и надежность']::text[],
    'Усилитель – это устройство, предназначенное для усиления электрического или оптического сигнала до требуемой мощности. Это может включать улучшение качества передачи данных или увеличение громкости аудиосигнала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e81393a2-d0f6-4164-8530-e552e4fc47e6',
    'Реактивный насос',
    'CONCEPT',
    ARRAY['самовозбуждающийся', 'высокодавленный', 'эффективен при работе с различными жидкостями', 'использует энергию потока']::text[],
    'Реактивный насос — это тип насоса, который использует энергию потока жидкости для самовозбуждения и поддержания работы. Он эффективно работает в системах с высоким давлением и может быть использован для перекачивания различных типов жидкостей.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '85df995c-4866-496b-988b-bde69fda3a96',
    'Флуоресцентный материал',
    'CONCEPT',
    ARRAY['излучение света под воздействием ультрафиолетового или инфракрасного излучения', 'высокая яркость', 'долговечность', 'энергоэффективность']::text[],
    'Флуоресцентный материал — это композит, способный излучать свет при воздействии ультрафиолетового или инфракрасного излучения. Такие материалы широко используются в освещении и рекламе благодаря их высокой эффективности и яркости.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6d927f12-b11d-42e6-856b-078b6737d6d4',
    'система рычагов',
    'CONCEPT',
    ARRAY['составляющие элементы - рычаги', 'передача силы или момента', 'многоступенчатая передача', 'адаптивность к различным нагрузкам', 'эффективность умножения усилия']::text[],
    'Система рычагов представляет собой механизм, состоящий из нескольких взаимодействующих рычагов, используемых для передачи и изменения силы или момента. Она применяется в различных отраслях, таких как машиностроение, строительство и медицина, благодаря своей способности умножать усилие при правильном расположении и угле наклона рычагов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1ecb0481-060c-4f81-b469-7ae299a62c7b',
    'теплообменник',
    'CONCEPT',
    ARRAY['эффективность теплообмена', 'температурный диапазон', 'материалы изготовления', 'тип конфигурации']::text[],
    'Теплообменник — это устройство, предназначенное для передачи тепла от одной жидкости или газа к другой через тонкостенную трубку или панель, не позволяющую прямому контакту流体介质。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '45184a12-8fbe-4c34-9307-7edfdbaade5d',
    'Магнитное поле',
    'CONCEPT',
    ARRAY['существует в области пространства вокруг магнитов или электрических токов', 'описывается линиями магнитного поля', 'направляется от северного к южному полюсу', 'влияет на движение магнитных и электрических объектов', 'измеряется в гауссах или теслах']::text[],
    'Магнитное поле — это область пространства, где присутствуют магнитные силы, влияющие на магнитные предметы или электрические токи. Оно описывается линиями магнитного поля и направляется от северного полюса к южному полюсу магнита.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '35f3df95-2bcc-4cb9-8c66-da291747fe04',
    'прицел',
    'CONCEPT',
    ARRAY['Точность', 'Угол обзора', 'Материал изготовления', 'Тип прицела (оптический/механический)', 'Приспособленность к различным условиям']::text[],
    'Прицел — это устройство, предназначенное для точного определения направления выстрела или взгляда при наблюдении. Он может быть механическим или оптическим и используется в различных областях, таких как военное дело, охота и спортивные стрельбы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e0036426-e90c-480f-b2de-5a246898a2ad',
    'усиление звука рупором',
    'CONCEPT',
    ARRAY['повышение громкости', 'улучшение направленности звукового сигнала', 'простота установки и использования', 'высокая эффективность', 'минимизация резонансов']::text[],
    'Рупор для усиления звука представляет собой конусообразную трубу, которая увеличивает громкость и направленность звукового сигнала. Это устройство используется в различных аудиосистемах для улучшения качества передачи звука на большие расстояния или в ограниченном пространстве.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1998b337-5dba-4a64-886a-f27056e3eb96',
    'механизм регулирования скорости',
    'CONCEPT',
    ARRAY['регулируемая скорость', 'точность управления', 'доступные режимы работы', 'защита от перегрузок']::text[],
    'Механизм регулирования скорости используется для контроля и изменения скорости работы机械设备用于控制和调整工作速度。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cc0908f5-5f34-48c4-9277-38fdccd056be',
    'воздушная турбина',
    'CONCEPT',
    ARRAY['Преобразование энергии', 'Состоит из статора и ротора', 'Работает на сжатом и нагретом воздухе', 'Механическая работа']::text[],
    'Воздушная турбина — это машина, преобразующая энергию сжатого и нагретого воздуха в механическую работу. Она состоит из статора и ротора, где движение ротора обеспечивается потоком воздуха.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd95061ae-51de-43f3-80d9-a02582cfddea',
    'Вентилятор',
    'CONCEPT',
    ARRAY['тип привода (электрический, пневматический)', 'скорость вращения', 'объемный поток воздуха', 'эффективность работы']::text[],
    'Вентилятор — это устройство, предназначенное для обеспечения циркуляции воздуха путем создания потока воздуха. Он может быть использован для охлаждения или выдувания вредных веществ из помещений.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9005a5e1-e18f-400f-8fed-8e8c3494ffa3',
    'угольная печь',
    'CONCEPT',
    ARRAY['эффективность сгорания', 'температурный режим', 'мощность', '材质耐热性', '维护保养要求']::text[],
    'Угольная печь — это устройство для сжигания угля, которое используется для нагрева помещений или производства тепловой энергии. Она обеспечивает эффективное использование угля как источника топлива и может быть установлена как в бытовых, так и промышленных условиях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ad00689a-814e-4ab3-9ef4-69254fcb53fd',
    'магнитный ротор',
    'CONCEPT',
    ARRAY['вращение', 'магнитное поле', 'энергоэффективность', 'максимальная скорость вращения']::text[],
    'Магнитный ротор является ключевым компонентом в электродвигателях и генераторах, состоящим из магнитов или магнитного материала, который вращается внутри статора для преобразования электрической энергии в механическую или наоборот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '78604972-8e47-4521-9278-1a730a203a3d',
    'механизм блокировки',
    'CONCEPT',
    ARRAY['предотвращение несанкционированного доступа', 'высокая надежность', 'возможность настройки доступа', 'компактность и эргономичность', 'совместимость с различными системами']::text[],
    'Механизм блокировки представляет собой систему, предназначенную для предотвращения несанкционированного доступа или использования объекта. Он может быть физическим (например, замок) или электронным (например, система шифрования).',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e701deed-3ce6-4074-b222-07aee9bd648d',
    'статор',
    'CONCEPT',
    ARRAY['состоит из обмоток провода', 'установлен на железяках', 'обеспечивает магнитное поле', 'не подвижен в процессе работы', 'важен для создания электрического тока или механического движения']::text[],
    'Статор является неподвижной частью электрогенератора или электродвигателя, обеспечивающей магнитное поле для создания тока или механического движения. Он состоит из обмоток провода на железяках и выполняет функцию генерации постоянного магнитного поля.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0da09b08-9cc9-4a1a-b93f-53067bf7e67a',
    'вращение пластинки',
    'CONCEPT',
    ARRAY['форма и размер', 'материал', 'скорость вращения', 'точность вращения', 'момент инерции']::text[],
    'Вращение пластинки — это процесс поворота тонкой дискообразной конструкции вокруг оси, что может использоваться в различных технических системах для перемещения или преобразования энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2c2402f1-9218-4edc-b5ac-b786a048b81a',
    'электронные токи',
    'CONCEPT',
    ARRAY['Поток электронов', 'Напряжение', 'Ток', 'Сопротивление', 'Энергия']::text[],
    'Электронные токи представляют собой поток электронов, движущихся по проводникам и являющиеся основой для передачи энергии и информации в различных технических системах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '742c4e34-4c53-44a6-9acf-f1ad9916ecfe',
    'Напряженная полупроводниковая область',
    'CONCEPT',
    ARRAY['Присутствие внешнего электрического поля', 'Перенос зарядов', 'Изменение электронных свойств', 'Участие в процессах дрейфа и диффузии']::text[],
    'Напряженная полупроводниковая область представляет собой зону, где полупроводник находится под воздействием внешнего электрического поля, что приводит к переносу зарядов и изменению электронных свойств материала. Такое состояние может быть достигнуто путем применения внешнего напряжения или благодаря внутреннему диффузному полю в структурах полупроводников.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7af52be3-e4dd-4962-930f-bc54ac941704',
    'Ионизирующая плазма',
    'CONCEPT',
    ARRAY['ионизация', 'высокая температура', 'высокое напряжение', 'электролюминесценция']::text[],
    'Ионизирующая плазма — это состояние вещества, при котором частицы материала находятся в ионизированном состоянии с высвобождением электронов. Она образуется при воздействии мощного источника энергии на газ или жидкость, приводя к образованию ионов и свободных электронов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b8b00f17-c489-459f-8bb7-c01115a69eba',
    'аналоговый счетный механизм',
    'CONCEPT',
    ARRAY['Физическое отображение значений', 'Использование механики или электроники', 'Прямое взаимодействие с пользователем', 'Непрерывное изменение состояния', 'Отсутствие цифровой обработки']::text[],
    'Аналоговый счетный механизм представляет собой устройство, которое физически отражает значения величин, таких как время или количество, на индикаторах в реальном времени. Этот механизм обычно состоит из движущихся частей, которые перемещаются под воздействием силы или электрического тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f1405988-72b5-4109-88a2-5d41ab69c1bb',
    'Электронный барьер',
    'CONCEPT',
    ARRAY['Защита от несанкционированного доступа', 'Использование электромагнитных полей', 'Минимальная видимость и шумность', 'Гибкость в интеграции с другими системами', 'Высокая надежность']::text[],
    'Электронный барьер — это система защиты, которая использует электромагнитные поля для предотвращения несанкционированного доступа к защищенному пространству или информации. Она может быть интегрирована в различные технические системы и работать на основе принципов физики и электроники.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e26a7885-e9f9-4367-99bf-4d7ffd4b34ef',
    'паровая труба',
    'CONCEPT',
    ARRAY['Материал изготовления', 'Теплоизоляция', 'Давление сопротивляемости', 'Гидравлическая прочность', 'Тип соединений']::text[],
    'Паровая труба — это металлический канал, используемый для транспортировки горячего пара. Она обеспечивает передачу энергии от источника нагрева к месту использования без контакта с водой.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f3dc856c-b61f-48d3-ba09-a3eb08daba2b',
    'труба с водой',
    'CONCEPT',
    ARRAY['материал', 'диаметр', 'длина', 'пропускная способность', '的压力不能用于此JSON响应中，请忽略这个词语。']::text[],
    'Труба с водой используется для транспортировки жидкости из одного места в другое. Она может быть выполнена из различных материалов, таких как металл или пластик, и имеет различные диаметры и длины в зависимости от требований к системе.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2cac411c-c903-472b-b1f9-67b5c4168d05',
    'Разгоняющая решетка',
    'CONCEPT',
    ARRAY['Увеличение скорости частиц', 'Использование заряженных частиц или полей', 'Применение в ядерной физике', 'Высокая эффективность передачи энергии', 'Материалы износостойкие']::text[],
    'Разгоняющая решетка — это устройство, используемое для увеличения скорости частиц или потока вещества путем их взаимодействия с заряженными частицами или полями. Она часто применяется в ядерной физике и исследовании высоких энергий.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7d14f65a-0f95-4cfd-b71b-b08054bafded',
    'Модулятор',
    'CONCEPT',
    ARRAY['Изменение параметров сигнала', 'Поддержка различных протоколов передачи данных', 'Эффективность передачи информации', 'Гибкость настройки', 'Устойчивость к помехам']::text[],
    'Модулятор — это устройство, которое изменяет параметры сигнала или передаваемой информации для обеспечения эффективной передачи данных по определенной связи. Он может изменять амплитуду, фазу или частоту сигнала в зависимости от используемого протокола.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6d0cda22-20dc-4fb4-b205-bbf578818a5d',
    'многомодульный демодулятор',
    'CONCEPT',
    ARRAY['многомодульная структура', 'высокая точность демодуляции', 'широкий диапазон частот', 'возможность настройки под различные типы сигнала', 'простота масштабирования']::text[],
    'Многомодульный демодулятор — это устройство, предназначенное для разъединения комплексного сигнала на его составные частотные компоненты с использованием нескольких модулей. Это позволяет эффективно обрабатывать и анализировать сигналы различных типов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cb42447b-105d-4228-95e0-731e209a7c34',
    'магнитный поток',
    'CONCEPT',
    ARRAY['создание магнитного поля', 'зависимость от источника тока', 'проникаем в металлы и некоторые материалы', 'не имеет начала или конца (как правило)', 'может быть сильным или слабым']::text[],
    'Магнитный поток представляет собой область пространства, где можно обнаружить влияние магнитного поля. Он создается движением электрически заряженных частиц или изменением электрического тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e6d854f4-46ec-4bcd-9747-a5bb364386db',
    'чеснок',
    'CONCEPT',
    ARRAY['подземные частички для использования', 'высокое содержание фитонцидов', 'используется в кулинарии и медицине', 'долговечность при хранении', 'различные сорта с различными вкусовыми характеристиками']::text[],
    'Чеснок — это растение, чьи подземные части используются в кулинарии как специя и лекарственное средство благодаря содержанию фитонцидов и других полезных веществ.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f2dae4f7-e708-4bdf-9cc2-5b0e01871ab3',
    'Пневмомотор',
    'CONCEPT',
    ARRAY['преобразование давления сжатого воздуха в механическую энергию', 'использование сжатого воздуха как источника энергии', 'простота конструкции и обслуживания', 'низкий уровень шума при работе']::text[],
    'Пневмомотор — это устройство, преобразующее давление сжатого воздуха в механическую работу. Он состоит из компрессора для подачи воздуха и цилиндра с поршнем для выполнения рабочего хода.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '95281b33-bbe4-4ece-bda8-93a2565d9e67',
    'канал ствола',
    'CONCEPT',
    ARRAY['Материал изготовления', 'Диаметр', 'Толщина стенки', 'Пропускная способность']::text[],
    'Канал ствола — это трубы или каналы, используемые для переноса газов, жидкостей или других веществ в промышленных и инженерных системах. Они обеспечивают безопасное и эффективное перемещение материалов от одного места к другому.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c546a738-5889-49b6-b28b-ad6276b005ce',
    'табулатурный лист',
    'CONCEPT',
    ARRAY['используется для клавишных инструментов', 'запись мест расположения нот на клавиатуре', 'прост в интерпретации для музыкантов', 'не требует знания традиционной музыкальной нотации']::text[],
    'Табулатурный лист — это документ, используемый для записи музыкальных инструкций в виде символов и чисел, представляющих места на клавиатуре пианино или другого клавишного инструмента. Он позволяет музыкантам легко интерпретировать позиции нот относительно клавиш без использования традиционных музыкальных знаков.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5231728f-2d36-4044-adc9-f0e6ab46afa5',
    'пневматический двигатель',
    'CONCEPT',
    ARRAY['работает на сжатом воздухе', 'преобразует энергию в механическую работу', 'может быть использован для различных приложений', 'имеет относительно низкий уровень шума и загрязнения', 'механизмы могут быть компактными']::text[],
    'Пневматический двигатель — это тип двигателя, работающего на сжатом воздухе. Он преобразует энергию сжатого газа в механическую работу.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'dd8aef1c-c5ca-4a6e-8d26-50f827d56601',
    'режущий механизм',
    'CONCEPT',
    ARRAY['Материал изготовления', 'Тип режущего инструмента', 'Предел прочности', 'Эффективность резания', 'Длительность службы']::text[],
    'Режущий механизм является ключевым компонентом в различных технологических процессах, таких как обработка материалов и производство. Он предназначен для выполнения механического разрезания или разделения материала на более мелкие части.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c6c98987-2b44-4b47-9eeb-d1a9678bfd30',
    'колебательный контур',
    'CONCEPT',
    ARRAY['индуктивность', 'емкость', 'период колебаний', 'частота колебаний', 'амплитуда']::text[],
    'Колебательный контур — это электрическая цепь, состоящая из индуктивности и емкости, которая может сохранять энергию в форме колебаний. Такие контуры широко используются в различных приборах для генерации и регулирования колебательных процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'dc1d76c4-60ad-4010-9138-37addcc3bdb7',
    'уплотнять рамкой',
    'CONCEPT',
    ARRAY['прочность', 'герметичность', 'плотность', 'компактность', 'температурная стабильность']::text[],
    'Уплотнять рамкой — это процесс увеличения плотности или компактности материала путем его сжатия в специальном устройстве, что повышает прочность и герметичность конструкции.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'daad8bf9-4b55-479d-b91e-10a720737545',
    'удлиненная труба',
    'CONCEPT',
    ARRAY['Увеличение длины трубопровода', 'Присоединяемый тип соединения', 'Материал изготовления (например, сталь, алюминий)', 'Диаметр и толщина стенки', 'Комплектация фитингами для монтажа']::text[],
    'Удлиненная труба — это специальный тип трубы, предназначенной для увеличения длины существующей системы. Она используется в различных инженерных системах для расширения протяженности трубопроводов без необходимости полного замены или переноса существующих элементов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd43e5a2a-1052-4df3-8f74-7cbdee8d010e',
    'Электрогенератор',
    'CONCEPT',
    ARRAY['мощность', 'эффективность', 'тип топлива', 'шумовая уровень', 'вес']::text[],
    'Электрогенератор — это устройство, преобразующее механическую энергию в электрическую. Он может работать на различных типах топлива и используется для обеспечения независимого источника энергии в различных ситуациях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '664056ab-5c48-421c-8ca4-d600e83f1079',
    'двигатель',
    'CONCEPT',
    ARRAY['тип топлива', 'мощность', 'эффективность', 'скорость вращения']::text[],
    'Двигатель — это устройство, преобразующее энергию одного типа в другую для выполнения механической работы. Он может работать на различных типах топлива и имеет различные конструкции в зависимости от его применения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8e3effc6-eb99-4a3f-9cac-c51712f9de83',
    'саморегулируемая система рулежки',
    'CONCEPT',
    ARRAY['автоматическое управление', 'самообучение', 'высокая точность', 'интеграция с системами безопасности']::text[],
    'Саморегулируемая система рулежки представляет собой автоматизированное решение для управления движением транспортных средств на аэродроме, которое способно самостоятельно корректировать параметры движения в зависимости от текущих условий и требований безопасности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a7623ca9-817b-4728-95b1-8cfa886ff8d9',
    'Положительная полупроводниковая область',
    'CONCEPT',
    ARRAY['доминирование дырок', 'низкая концентрация свободных электронов', 'возможность образования напряженности', 'влияние на проводимость полупроводника', 'потенциальная область для акцепторов']::text[],
    'Положительная полупроводниковая область — это регион в полупроводнике, где доминируют положительно заряженные дырки. В этом районе концентрация дырок превышает концентрацию свободных электронов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6b7e93d1-19ea-4b63-845f-8f460348d437',
    'система обратной связи',
    'CONCEPT',
    ARRAY['Автоматическое управление', 'Прямое взаимодействие с объектом управления', 'Мгновенная корректировка параметров', 'Информационная обратная связь']::text[],
    'Система обратной связи представляет собой механизм, который позволяет мониторить и регулировать работу технических систем в реальном времени, обеспечивая стабильную и эффективную их функционирование.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '12f8bfb8-53f3-4f08-9846-43ff7b58b4c6',
    'сигнальный вход',
    'CONCEPT',
    ARRAY['Принимает сигналы', 'Переформатирует сигналы', 'Поддерживает различные протоколы', 'Интегрируется с различными устройствами', 'Обеспечивает защиту от перегрузки']::text[],
    'Сигнальный вход — это компонент, который принимает электрические или оптические сигналы от внешних устройств и преобразует их в формат, понятный для системы. Этот узел обычно используется для сбора данных или управления процессами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4571f788-26d6-4ab5-ba95-8b3d5db4c6dd',
    'многополосный фильтр',
    'CONCEPT',
    ARRAY['множественное разделение частот', 'адаптивная настройка', 'высокая точность фильтрации', 'компактный размер', 'широкий диапазон применения']::text[],
    'Многополосный фильтр — это тип фильтра, который способен изменять несколько частотных диапазонов одновременно. Он состоит из нескольких отдельно настроенных полосовых фильтров и используется для разделения сигнала на различные частотные компоненты.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3de8671d-93e8-475c-be23-9742d2d2b9aa',
    'Электромагнитный преобразователь',
    'CONCEPT',
    ARRAY['Принцип работы на основе Лоренца', 'Передача энергии или информации', 'Высокая точность и надежность', 'Малый размер и легкость']::text[],
    'Электромагнитный преобразователь преобразует электрическую энергию в магнитное поле и наоборот, используя принцип взаимодействия между переменным током и магнитным полем для передачи силы или информации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a87057b7-4c9f-4868-b0fa-1840a1dcebdb',
    'сигнальный выход',
    'CONCEPT',
    ARRAY['Тип сигнала', 'Напряжение выхода', 'Скорость передачи информации', 'Интеграция с другими системами']::text[],
    'Сигнальный выход представляет собой элемент системы, который передает информацию о состоянии или событии в другую часть устройства или внешнюю систему. Он может быть активным или пассивным и используется для управления другими компонентами или для отображения состояния системы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd42ac7c3-387d-4a81-bbca-9ed77b6231ce',
    'механизм воспламенения',
    'CONCEPT',
    ARRAY['точность зажигания', 'надежность работы', 'скорость реакции', 'температурная стойкость', 'компактность']::text[],
    'Механизм воспламенения представляет собой систему или устройство, предназначенную для запуска процесса горения в двигателях внутреннего сгорания и других приборах. Он обеспечивает точное и надежное зажигание топливной смеси.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '40c930e4-07ce-4b59-aae1-7c20277e91b7',
    'рефрижераторный контейнер',
    'CONCEPT',
    ARRAY['температуровый контроль', 'система охлаждения', 'изоляция от внешней среды', 'электронное мониторинг']::text[],
    'Рефрижераторный контейнер — это специализированный тип контейнера, предназначенный для хранения и транспортировки продуктов питания и других материалов при определенных температурных условиях. Он оснащен системами охлаждения и термостатирования, позволяющими поддерживать заданную температуру в течение длительного времени.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2049b364-e333-4ee5-8d3e-0bac545d16f5',
    'Микроволновая антенна',
    'CONCEPT',
    ARRAY['работает в диапазоне микроволн', 'высокая направленность передачи сигнала', 'малый размер и вес', 'высокая скорость передачи данных', 'достаточная чувствительность для приема слабых сигналов']::text[],
    'Микроволновая антенна — это специализированное устройство для передачи и приема радиоволн в диапазоне микроволн, используемое в системах связи и радиометрического мониторинга.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1d5e9fad-d35c-4687-8716-37f052cc86bd',
    'удлиненная шланг',
    'CONCEPT',
    ARRAY['протяженность', 'материал изготовления', '的压力不能出现在答案中，已修正。']::text[],
    'Удлиненный шланг используется для увеличения протяженности трубопровода или системы подачи жидкости, газа или воздуха без ущерба для давления и потерь энергии. Он может быть изготовлен из различных материалов, таких как резина, пластик или металл, в зависимости от требуемых условий эксплуатации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e6658645-0ed4-442a-8a50-e05631067296',
    'усилитель мощности',
    'CONCEPT',
    ARRAY['Увеличение мощности сигнала', 'Стабилизация напряжения', 'Прочность конструкции', 'Эффективность передачи информации']::text[],
    'Усиливающий узел используется для увеличения мощности сигнала или напряжения, что позволяет передавать информацию на большие расстояния без потери качества. Этот узел играет ключевую роль в системах связи и электроники, обеспечивая стабильность и надежность работы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ecb43462-f5e8-417a-b070-d8111b9ef396',
    'Компьютерный процессор',
    'CONCEPT',
    ARRAY['производительность', 'частота процессора', 'количество ядер', 'размер кэш-памяти', 'технология производства']::text[],
    'Компьютерный процессор является центральным элементом системы, который выполняет основные вычислительные задачи и управляет работой других компонентов. Он обрабатывает инструкции программного обеспечения и преобразует их в действия оборудования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0338457f-6f13-4aab-a6f1-f15578513b73',
    'Реактивная турбина',
    'CONCEPT',
    ARRAY['использует пар или газ как источник энергии', 'преобразует энергию в механическую работу', 'состоит из статора и ротора с лопатками', 'высокая скорость работы', 'эффективность преобразования энергии']::text[],
    'Реактивная турбина — это тип энергетического оборудования, который преобразует энергию пара или газа в механическую работу. Она состоит из статора и ротора с рядом лопаток, которые поворачиваются под воздействием потока высокоскоростного газа или пара.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '20591e17-4ffa-4fb7-ba41-fcc4682b32c5',
    'усиление звука',
    'CONCEPT',
    ARRAY['Увеличение уровня громкости', 'Приставка усиления', 'Эффективность передачи сигнала', 'Принцип работы', 'Типы усилителей']::text[],
    'Усиление звука — это процесс увеличения амплитуды электрического сигнала, передающегося через акустическую систему, что приводит к повышению громкости воспроизводимых звуков. Этот процесс может осуществляться с использованием специализированного оборудования или программного обеспечения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b2edc5e7-8d09-4e19-9482-2f05d084ffa4',
    'подавать исходные нити',
    'CONCEPT',
    ARRAY['исходные данные', 'сигнальная функция', 'интеграция с другими узлами', 'модульность', 'надежность']::text[],
    'Концептуальный узел «подавать исходные нити» представляет собой начальную точку или источник для запуска процессов в системе, обеспечивающий поставку основных компонентов или сигналов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'aadd4c58-17e2-43d7-8f2c-30247df433e0',
    'полупроводник',
    'CONCEPT',
    ARRAY['низкая проводимость при нормальных условиях', 'возможность изменения свойств с помощью примесей', 'чувствительность к температуре', 'широкий диапазон применения в различных устройствах', 'высокая чувствительность к свету']::text[],
    'Полупроводник — это материал сconductivity между проводниками и диэлектриками, который может изменять свои электрические свойства в зависимости от температуры и присутствия примесей. Полупроводники широко используются в производстве микросхем, транзисторов и других элементов электроники.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7c2e2eef-5898-4c27-bca0-e2f94a9fd91c',
    'удлиненный ствол',
    'CONCEPT',
    ARRAY['Увеличенная длина', 'Повышение дальности стрельбы', 'Улучшенная точность', 'Дополнительные возможности модификации']::text[],
    'Удлиненный ствол представляет собой увеличенную версию существующего оружейного ствола, предназначенная для улучшения дальности стрельбы и точности. Такие стволы часто используются в военной технике и спортивном стрелковом оружии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '77839d65-1d5e-4357-a083-4f8551e0e647',
    'компрессор',
    'CONCEPT',
    ARRAY['Направление сжатия', 'Эффективность работы', 'Материал корпуса', 'Тип компрессора']::text[],
    'Компрессор — это устройство, которое используется для повышения давления газов или жидкостей. Он работает путем сжатия рабочей среды, что увеличивает ее плотность и давление.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2b858fa3-0d4e-44f7-9208-7f20f5892214',
    'Турбина',
    'CONCEPT',
    ARRAY['Эффективность преобразования энергии', 'Мощность', 'Давление перед входом', 'Скорость вращения', 'Тип топлива']::text[],
    'Турбина — это двигатель, преобразующий энергию газов, движущихся из состояния высокой энергии в состояние низкой энергии, в механическую или электрическую энергию. Она состоит из статора и ротора с лопатками, которые поворачиваются под действием потока газов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c9a62b29-08da-4c44-a186-e58d830de97e',
    'сolenoid阀',
    'CONCEPT',
    ARRAY['电磁驱动', '开关动作迅速', '结构紧凑', '操作灵活', '响应时间短']::text[],
    'Сolenoid阀是一种通过电磁线圈的通电状态来控制阀门开闭的自动化装置，广泛应用于各种流体控制系统中。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e9c82b75-795f-4b19-8e4e-d23b17e9c92c',
    '杠杆',
    'CONCEPT',
    ARRAY['механическое устройство', 'преобразование усилия', 'закон параллельных сил', 'длина arms', 'принцип действия']::text[],
    'Лever — это механический узел, который позволяет преобразовывать силу приложения. Он работает на основе закона параллельных сил и может увеличивать или уменьшать усилие в зависимости от соотношения длины его двухarms.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e8b6502c-5694-47b7-8170-1b9e416bf18c',
    'вакуумная транзисторная трубка',
    'CONCEPT',
    ARRAY['работа в вакууме', 'высокая мощность', 'широкий диапазон частот', 'длительный срок службы', 'высокая стабильность']::text[],
    'Вакуумная транзисторная трубка — это электронный элемент, использующий вакуум для создания электрического потока между анодом и катодом. Она применяется в радиотехнике для усиления сигнала и регулирования тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);

COMMIT;
