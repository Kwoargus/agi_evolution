BEGIN;

INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2245e011-2f2b-4cc2-a31a-2f39616bdee8',
    'Магнитное поле',
    'CONCEPT',
    '{"properties": ["Ориентация", "Строгость (устойчивость)", "Линии магнитного поля", "Максимальная индукция", "Закон Ампера"]}'::jsonb,
    'Магнитное поле — это область пространства, где присутствуют магнитные силы, которые могут действовать на другие магнитные объекты или электрические токи. Оно возникает вокруг магнитных предметов и электрических проводов с течением тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '42d8a751-7328-4b5d-9f43-97a47dfa15b0',
    'Отрицательная полупроводниковая область',
    'CONCEPT',
    '{"properties": ["большее количество дырок", "незаряженные электроно-дырочная пара", "свободные электроны являются проводниками", "низкая концентрация электронов"]}'::jsonb,
    'Отрицательная полупроводниковая область, или н-типа области, характеризуется наличием большего количества карбункулов (дырок) по сравнению с электронами. В таких областях электроны легко переходят в состояние свободных, что делает их проводниками.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '13aff0e1-076f-48b4-a60f-4a9ee2b6ef7b',
    'удлиненная труба',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
    'Концептуальный узел: удлиненная труба',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b1195471-934c-4c06-a7a9-2307c0f41525',
    'магнитный ротор',
    'CONCEPT',
    '{"properties": ["Содержащий магнитные материалы", "Способен вращаться", "Создать магнитное поле", "Взаимодействие со статором", "Передача механической энергии"]}'::jsonb,
    'Магнитный ротор — это ключевой компонент в электродвигателях и генераторах, состоящий из магнитного материала, который вращается внутри статора. Его функция заключается в создании переменного или постоянного магнитного поля для преобразования электрической энергии в механическую и наоборот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'fefb665d-f874-44d1-850c-63f26752cc8c',
    'пропускать нити',
    'CONCEPT',
    '{"properties": ["дифференциация потока", "пропускная способность", "интеграция с другими системами", "настраиваемость параметров пропуска", "состояние выхода"]}'::jsonb,
    'Узел ''пропускать нити'' предназначен для управления потоком данных или материала, позволяя определенной части пройти через него без изменения. Этот узел часто используется в системах управления производственными процессами и логистике.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5ba488d0-c7c0-4adb-9f49-380780040e8e',
    'пороховой заряд',
    'CONCEPT',
    '{"properties": ["Взрывная сила и точность", "Композиция", "Вес и размер", "Совместимость с Fuze", "Экологическая стабильность"]}'::jsonb,
    'Пороховой заряд представляет собой небольшое количество взрывчатого вещества, предназначенное для обеспечения точного контроля над моментом и силой взрыва. Он используется в различных военных и гражданских приложениях, таких как минирование и строительство.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '727be916-fbfc-4d53-ac20-f4f38dd727ef',
    'Неуравновешенная полупроводниковая область',
    'CONCEPT',
    '{"properties": ["зарядное несоответствие", "внутреннее электрическое поле", "ноносители заряда", "нестационарность", "эффект Фетта"]}'::jsonb,
    'Неуравновешенная полупроводниковая область представляет собой участок полупроводника, в котором количество заряженных частиц (ноносителей заряда) отличается от количества электронов и дырок. Это приводит к формированию внутреннего электрического поля, которое влияет на движение зарядов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'dd802fa3-97f4-43b6-90e1-8ff380a06529',
    'аналоговый компьютер',
    'CONCEPT',
    '{"properties": ["работает с аналоговыми сигналами", "моделирует физические процессы", "быстрое вычисление приближенных решений", "простота интерпретации результатов"]}'::jsonb,
    'Аналоговый компьютер — это устройство для вычисления математических функций с использованием аналоговых сигналов. Он оперирует с переменными величинами, такие как напряжение и ток, что позволяет ему моделировать физические процессы в реальном времени.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '851d7695-f40e-44ab-ad23-12b5371ca3bf',
    'энергосберегающий велосипедный двигатель',
    'CONCEPT',
    '{"properties": ["Автоматическая адаптация к нагрузкам", "Энергоэффективность", "Оптимизация движения", "Универсальность применения", "Снижение физической нагрузки"]}'::jsonb,
    'Энергосберегающий велосипедный двигатель представляет собой инновационное решение, которое позволяет существенно увеличить эффективность использования энергии при езде на велосипеде. Этот двигатель автоматически адаптируется к нагрузкам и условиям движения, обеспечивая оптимальную производительность и экономию энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a80aaad9-9f7e-4edb-a279-b0be01c2d19a',
    'чеснок',
    'CONCEPT',
    '{"properties": ["полезные свойства", "специфический вкус", "использование в кулинарии", "лекарственные качества", "семейство луковых"]}'::jsonb,
    'Чеснок — это растение из семейства луковых, известное своими полезными свойствами и специфическим вкусом. Его корни используются в кулинарии и традиционной медицине для приготовления блюд и лекарственных средств.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b479d919-88d0-40ff-86a2-29fc0fbd30a8',
    'принцип вращения',
    'CONCEPT',
    '{"properties": ["круговое движение", "периодичность", "угловая скорость", "момент инерции", "ускорение центростремительное"]}'::jsonb,
    'Принцип вращения описывает движение тела вокруг оси, которое может быть круговым или линейным. Этот процесс характеризуется постоянством направления вектора угловой скорости для невыпуклых тел и периодичностью для колебательных систем.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ca6bc4d4-8d83-44e6-8878-58011f0d0ea6',
    'сигнальный вход',
    'CONCEPT',
    '{"properties": ["тип", "_SIGNAL_ стандарт", "диапазон ввода", "Электрическое изоляция", "время отклика"]}'::jsonb,
    'Сигнальный вход является интерфейсом для получения внешних сигналов или данных, которые могут быть использованы в системе для управления процессами или обработки информации. Он может принимать различные типы сигналов, такие как электрические импульсы, оптические сигналы или механические воздействия.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0be7a16e-9a2c-4f79-8ddb-1ec985f1922f',
    'Электромагнитный преобразователь',
    'CONCEPT',
    '{"properties": ["Электромагнитное взаимодействие", "Преобразование сигналов", "Высокая точность", "Широкий диапазон рабочих температур", "Малый размер и вес"]}'::jsonb,
    'Электромагнитный преобразователь преобразует электрический сигнал в механическое движение или наоборот, используя взаимодействие магнитного поля с током. Это устройство широко применяется в системах управления, измерениях и приводах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd3c39da7-ced3-4e44-87cc-0a746aba43cd',
    'Реактивная решетка',
    'CONCEPT',
    '{"properties": ["реактивность", "высокая производительность", "контроль процесса", "гибкость применения", "энергетическая эффективность"]}'::jsonb,
    'Реактивная решетка - это тип системы, которая использует реакцию между двумя или более компонентами для получения желаемого результата. Она часто применяется в химической инженерии и биотехнологиях для эффективного проведения химических реакций.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8bcade44-cbf9-407d-9863-b78a6219b7b6',
    'Гидравлический насос',
    'CONCEPT',
    '{"properties": ["механическое преобразование энергии", "пumping capacity (объемный поток)", "pressure rating (давление)", "efficiency (эффективность)", "operating speed (скорость работы)"]}'::jsonb,
    'Гидравлический насос преобразует механическую энергию в гидравлическую, поднимая жидкость к требуемой высоте или направляя ее через трубопроводы для выполнения различных задач. Он состоит из движителя и рабочего цилиндра, который обеспечивает непрерывное перемещение жидкости.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e8b8e454-f216-4035-a074-2839cee100a7',
    'сolenoid',
    'CONCEPT',
    '{"properties": ["электromагнитное приводное устройство", "Контроль состояния переключателя", "Ответ time", "Прост в использовании", "применим к различным типам медиа"]}'::jsonb,
    'Сolenoid — это автоматизированное устройство управления, использующее магнитное поле, создаваемое при подаче энергии на электромагнитную катушку, для открытия или закрытия клапана. Он широко используется для регулирования и перекрытия потока в гидравлических системах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1bdc2465-b53a-4f06-a685-63b77f6ddcd1',
    'Полупроводник с p-проводимостью',
    'CONCEPT',
    '{"properties": ["создание положительно заряженных карбонильных дырок", "более высокая концентрация дырок по сравнению с нейтральными электронами", "высокая проводимость при наличии достаточного количества дырок", "чувствительность к температуре и освещению", "использование в транзисторах и диодах"]}'::jsonb,
    'Полупроводник с p-проводимостью является типом полупроводника, где большинство электрических зарядов переносятся с помощью положительно заряженных карбонильных дырок. Это достигается путем добавления примесей с пустыми валентными орбитальными состояниями в полупроводник, что создает больше возможностей для образования дырок.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ebe02fc3-3902-4adc-9fdf-347bced3f680',
    'антенна с высоким gain',
    'CONCEPT',
    '{"properties": ["высокий коэффициент усиления", "направленность излучения", "широкий диапазон частот", "эффективность передачи данных", "уменьшенная чувствительность к помехам"]}'::jsonb,
    'Антенна с высоким gain используется для усиления сигнала радиоволн, обеспечивая более эффективное передачу и прием данных. Такие антенны обычно имеют направленный характер излучения и могут работать в широком диапазоне частот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b3de5555-959f-483f-94bd-4f6afbd9a973',
    'Электро-магнитное поле',
    'CONCEPT',
    '{"properties": ["Зависит от движения зарядов", "Влияет на движение других зарядов и токов", "Состоит из электрической и магнитной компонент", "Моделируется с помощью уравнений Максвелла", "Изменяется со временем при наличии переменных зарядов или токов"]}'::jsonb,
    'Электро-магнитное поле представляет собой область пространства, где существуют заряды или токи, влияющие на другие заряды и токи через силу электростатического и магнитного взаимодействия. Это поле возникает вокруг движущихся зарядов и постоянных зарядов и имеет способность воздействовать на эти заряды или токи, изменяя их движение.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '92138263-6cef-43fc-b1d9-6dc7d68b9b25',
    'спиральная пружина',
    'CONCEPT',
    '{"properties": ["энергия хранения", "поглощение колебаний", "восстановление формы", "пропорциональность упругости", "многослойность"]}'::jsonb,
    'Сpiral spring, также известная как спиральная пружина или спираль, представляет собой стержень с обернутыми вокруг оси витками, которые могут деформироваться под нагрузкой и восстанавливать свою форму при удалении нагрузки. Она используется для хранения и выпуска энергии, а также для поглощения колебаний и сил.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '01bd29b8-ebce-4f65-808e-fad7df11a9fc',
    'электронные токи',
    'CONCEPT',
    '{"properties": ["Поток электронов", "Напряжение", "Сопротивление", "Тока интенсивность"]}'::jsonb,
    'Электронные токи представляют собой поток электронов, движущихся по проводникам илиSemiconductor materials. Эти токи являются основой для функционирования большинства современных электротехнических устройств и систем.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ebdd56a7-0bd8-44b6-8d07-764c4e9e99db',
    'Напряженная полупроводниковая область',
    'CONCEPT',
    '{"properties": ["Присутствие внешнего электрического поля", "Смещение зарядов", "Изменение внутренних свойств полупроводника", "Могут возникать в результате внешних воздействий"]}'::jsonb,
    'Напряженная полупроводниковая область представляет собой зону, где полупроводник находится под действием внешнего электрического поля, что приводит к смещению зарядов и изменению внутренних свойств материала. Это состояние может быть создаваемо при применении внешнего напряжения или в результате диффузии заряженных частиц.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '168b57e0-ab88-431d-b290-69bfc2fdf402',
    'энергия пружины',
    'CONCEPT',
    '{"properties": ["коэффициент упругости", "степень деформации", "потенциальная энергия", "модуль упругости", "материал"]}'::jsonb,
    'Энергия пружины представляет собой потенциальную энергию, хранящуюся в деформированной пружине, которая может быть преобразована в кинетическую энергию при релаксации. Эта энергия зависит от степени сжатия или растяжения пружины и коэффициента упругости материала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cd35abd3-7bc3-4090-810a-2bc018afed33',
    'Компрессор',
    'CONCEPT',
    '{"properties": ["тип", "коэффициент давления", "эффективность", "сила", "расход воздуха"]}'::jsonb,
    'Компрессор — это устройство для повышения давления газа или жидкости путем сжатия. Он играет ключевую роль в различных системах, таких как холодильные установки и промышленное производство.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '64e970b4-d8a4-41a4-8efa-abf80a2f456e',
    'Барьерное окно',
    'CONCEPT',
    '{"properties": ["изоляция", "регулируемый доступ", "высокая прочность", "энергоэффективность"]}'::jsonb,
    'Барьерное окно представляет собой технологическое решение, предназначенное для создания временной или постоянной преграды между двумя средами, обеспечивая контроль доступа и защиту от различных факторов воздействия.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f8f0584f-7017-4b9a-a95b-1ce84d6e09eb',
    'Турбина',
    'CONCEPT',
    '{"properties": ["тип", "Принцип работы", "эффективность", "Выходная мощность", "обероты в минуту"]}'::jsonb,
    'Турбина — это двигатель, преобразующий энергию потока газа или жидкости в механическую работу. Она состоит из статора и ротора, где ротор вращается под действием тока или давления потока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c743b99e-f58c-4e73-8ef8-a597f9286f19',
    'удлиненный ствол',
    'CONCEPT',
    '{"properties": ["длина", "повышение дальности стрельбы", "улучшенная точность", "компактность при увеличенной длине", "совместимость с стандартными компонентами"]}'::jsonb,
    'Удлиненный ствол представляет собой увеличенную версию стандартного ствола оружия или пневматического оружия, предназначенную для повышения дальности стрельбы и точности. Такие стволы часто используются в охотничьих ружьях и пневматических пистолетах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6870c714-eebe-4bdd-8616-3cd3a6bdb7dd',
    'вилка',
    'CONCEPT',
    '{"properties": ["материал", "напряженность тока", "изоляционные свойства", "изоляционные свойства"]}'::jsonb,
    'Вилка — это технический узел, используемый для подключения нескольких проводов или кабелей к одной точке. Она обеспечивает равномерное распределение тока и может быть выполнена из различных материалов с разными электрическими характеристиками.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '30f40647-52fe-4032-a745-bf04807d18e4',
    'саморегулируемая система рулежки',
    'CONCEPT',
    '{"properties": ["Автоматическая корректировка", "Безопасность движения", "Энергосбережение", "Поддержание стабильности"]}'::jsonb,
    'Саморегулируемая система рулежки представляет собой автоматизированное решение, которое способно самостоятельно корректировать и оптимизировать параметры управления движением транспортного средства на рулежной дорожке. Она обеспечивает стабильность и безопасность движения, адаптируясь к различным условиям и нагрузкам.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6559e19e-4f92-4ade-92f6-85c610dc965d',
    'многополосный фильтр',
    'CONCEPT',
    '{"properties": ["многополосность", "высокая точность фильтрации", "адаптивные параметры", "широкий диапазон частот"]}'::jsonb,
    'Многополосный фильтр предназначен для разделения входного сигнала на несколько полос частот, каждый из которых может быть отфильтрован с разными параметрами. Этот тип фильтра часто используется в системах связи и звукообработке для обеспечения высокой точности фильтрации различных диапазонов частот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '372231db-9cf2-46eb-bfce-6c43956bbab3',
    'Положительная полупроводниковая область',
    'CONCEPT',
    '{"properties": ["высокое содержание дырок", "низкая концентрация свободных электронов", "возможность образования при воздействии внешних факторов", "имеет положительную зарядность в целом", "играет ключевую роль в работе полевых транзисторов"]}'::jsonb,
    'Положительная полупроводниковая область является зоной, где концентрация дырок (положительно заряженных частиц) превышает концентрацию свободных электронов. Она образуется при создании барьерного диэлектрического контакта с полупроводником или под действием внешнего поля.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0050aee9-7b72-4db2-9b83-72be5d9e61ea',
    'ножки-велосипедные педали',
    'CONCEPT',
    '{"properties": ["улучшенная устойчивость", "равномерное распределение нагрузки", "простая интеграция в существующие системы", "высокая стабильность", "легкость монтажа"]}'::jsonb,
    'Ножки-велосипедные педали представляют собой уникальное решение для устойчивости и стабильности в технических системах, таких как мобильные платформы или роботизированные устройства. Они обеспечивают равномерную нагрузку и предотвращают опрокидывание благодаря своей форме и конструкции.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd61485eb-1c42-49e1-837a-98f75977b313',
    'усилитель мощности',
    'CONCEPT',
    '{"properties": ["Увеличение мощности сигнала", "Поддержание качества сигнала", "Эффективность усиления", "Стабильность работы", "Коэффициент усиления"]}'::jsonb,
    'Усиливающий узел используется для увеличения мощности сигнала или напряжения без существенного снижения качества сигнала. Он обычно применяется в системах передачи и приема сигналов, где требуется повышение уровня сигнала для обеспечения надежной передачи информации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3ba7c18d-e9fe-4ee2-9b00-a13fc95beb96',
    'Микросхема',
    'CONCEPT',
    '{"properties": ["интеграция множества компонентов", "миниатюрный размер", "высокая надежность", "широкий диапазон применений"]}'::jsonb,
    'Микросхема — это миниатюрное электронное устройство, состоящее из множества транзисторов и других компонентов, интегрированных на одном кристалле semiconducting материала. Она используется в различных приборах для выполнения специфических функций или процессов управления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0d28e7ae-76fa-432f-b719-cec78f66497f',
    'Усилитель',
    'CONCEPT',
    '{"properties": ["Увеличение мощности сигнала", "Сохранение частотной характеристики", "Шумоподавление", "Эффективность преобразования энергии"]}'::jsonb,
    'Усилитель - это устройство, которое увеличивает силу сигнала без значительного изменения его частотной характеристики. Оно используется в различных системах связи и звука для усиления слабых сигналов до уровня, приемлемого для дальнейшей обработки или передачи.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2a4db07b-a838-488a-a3c7-d5a232f175f2',
    'эллиптический тренажёр',
    'CONCEPT',
    '{"properties": ["гладкое эллиптическое движение", "полная нагрузка на мышцы", "мягкость для суставов", "регулируемая интенсивность тренировки"]}'::jsonb,
    'Эллиптический тренажёр представляет собой спортивное оборудование, предназначенное для выполнения упражнений на основе эллиптического движения, что обеспечивает полную нагрузку на мышцы нижних конечностей и корпуса без риска для суставов благодаря гладкой амплитуде движений.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'cb7ac572-929a-44fb-b0c1-a8929f4d4eef',
    'механизм переключения',
    'CONCEPT',
    '{"properties": ["переключаемое состояние", "скорость реакции", "механизм блокировки", "защита от повреждений", "компактность"]}'::jsonb,
    'Механизм переключения представляет собой устройство, предназначенное для изменения состояния или режима работы системы. Это может включать отключение и включение электрических цепей, смену направления движения механизмов или изменение параметров процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9f301dc9-e557-4033-bec4-c2d69412d55e',
    'вращение пластинки',
    'CONCEPT',
    '{"properties": ["механизм вращательного движения", "пластинчатый элемент", "электрический или гидравлический привод", "программное управление", "точность вращения"]}'::jsonb,
    'Концептуальный узел «вращение пластинки» представляет собой механизм, который обеспечивает поворот или вращательное движение вокруг оси для пластинчатых элементов. Этот процесс может быть реализован с помощью электрического мотора или гидравлического привода, контролируемого посредством программного обеспечения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ef895e9d-b54e-4e9f-8beb-335edf7a487c',
    'цифровой индикатор',
    'CONCEPT',
    '{"properties": ["цифры показывают", "регулировка яркости", "температура рабочей среды", "время отклика"]}'::jsonb,
    'Цифровой индикатор — это устройство, которое отображает числовые значения или символы на дисплее. Такие устройства широко используются в промышленности и бытовых приборах для представления информации в цифровом формате.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7459e919-814b-4b53-afeb-d5ab30d3d965',
    'интегратор',
    'CONCEPT',
    '{"properties": ["объединение сигналов", "обработка сигналов", "усиление сигнала", "комплексная работа с различными источниками", "преобразование сигналов"]}'::jsonb,
    'Интегратор — это компонент или устройство, которое объединяет и обрабатывает сигналы от различных источников для обеспечения согласованной работы системы. Он может включать функции усиления, фильтрации и преобразования сигналов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9a302b87-26d0-4997-ae27-954e97e8c189',
    'супергетеродинный приемник',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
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
    '87eb0e59-a2a8-41c1-a248-ab403d0fd152',
    'жернова',
    'CONCEPT',
    '{"properties": ["тип", "直径大小", "齿形设计", "耐磨性", "转速"]}'::jsonb,
    'Жернова — это механические устройства, состоящие из параллельно расположенных колес с зубьями или шипами, которые используются для перемола материалов в различных промышленных и пищевых процессах. Они могут быть изготовлены из различных материалов, таких как сталь или дерево, и работают путем приложения силы к одному жернову, что вызывает их вращение и взаимодействие с другим жерновом для перемола.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8fd71ad7-c7fd-47f6-af0c-4c2c4514a14c',
    'энергия воды',
    'CONCEPT',
    '{"properties": ["Эффективность преобразования", "Стоимость установки", "Возобновляемость", "Влияние на окружающую среду"]}'::jsonb,
    'Энергия воды относится к методам генерации энергии, использующим потоки или течения воды. Это может включать гидроэлектростанции и другие системы, которые преобразуют потенциальную и кинетическую энергию воды в электрическую энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e518c555-0141-4cbe-84e3-e72f2bc99108',
    'Компьютерный процессор',
    'CONCEPT',
    '{"properties": ["вычислительная мощность", "частота процессора", "количество ядер", "технология производства", "эффективность энергопотребления"]}'::jsonb,
    'Компьютерный процессор является центральным элементом системы, отвечающим за выполнение инструкций программы и управление другими компонентами компьютера. Он характеризуется высокой скоростью обработки данных и эффективностью энергопотребления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a48eb9dd-d550-4b5c-9937-5f243c62a4fa',
    'механизм регулирования скорости',
    'CONCEPT',
    '{"properties": ["скоростная диапазонность", "точность регулирования", "устойчивость к внешним воздействиям", "энергопотребление"]}'::jsonb,
    'Механизм регулирования скорости предназначен для контроля и поддержания заданной скорости движения объекта. Он может быть применен в различных системах, таких как промышленные машины, транспортные средства или автоматизированные системы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '62ea3615-5ec3-4a8d-8c35-403007ca409a',
    'затвор',
    'CONCEPT',
    '{"properties": ["类型", "Действие выключателя", "водонепроницаемость", "Метод выполнения операции", "Применимые средства"]}'::jsonb,
    'Затвор — это устройство для управления потоком жидкости или газа в трубопроводе, которое может полностью закрыть или открыть проход через него. Затворы могут быть различных типов (например, подъемные, поворотные и т.д.), каждый из которых имеет свои специфические характеристики.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1b72534d-06a2-409e-8ba5-5d7d7977ee40',
    'водород',
    'CONCEPT',
    '{"properties": ["легкость", "высокая энергетическая плотность", "химически активен", "жидкий при низких температурах и давлениях", "взаимодействует с кислородом"]}'::jsonb,
    'Водород является легчайшим элементарным веществом с атомной массой 1 и символом H в периодической таблице. Это газ при стандартных условиях, обладающий высоким энергетическим содержанием на единицу объема.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '149e9047-dc95-4ae7-93c0-104d93bc9aff',
    'Электромагнитная линза',
    'CONCEPT',
    '{"properties": ["регулируемая магнитная полоса", "Высокая энергоэффективность", "без физического контакта", "Широкополосный отклик", "Кoмпактный дизайн"]}'::jsonb,
    'Электромагнитная линза — это устройство, использующее переменные магнитные поля для фокусировки или дефокусировки электронного потока. Она работает на принципе Ленца и может использоваться в различных приложениях, таких как микроскопы и частицы-加速器。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0d756b18-3bc0-4d25-9fe7-683445d7112d',
    'энергия электромагнита',
    'CONCEPT',
    '{"properties": ["Электромагнитное поле", "Переменная магнитная поток", "Энергетическая динамика", "Проницаемость среды", "Проводимость"]}'::jsonb,
    'Энергия электромагнита представляет собой энергию, возникающую из взаимодействия электрических и магнитных полей. Она используется в различных устройствах, таких как генераторы, моторы и лампы накаливания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b92437b1-c290-436b-afe6-087375b2a251',
    'Электронная матрица',
    'CONCEPT',
    '{"properties": ["Преобразование сигналов", "Эффективность передачи информации", "Динамический диапазон", "Ответственность за качество изображения"]}'::jsonb,
    'Электронная матрица — это устройство, преобразующее электрические сигналы в оптические изображения или наоборот. Она широко используется в телевизорах, мониторах компьютеров и камерах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5a917883-b34d-45a2-8dcb-06f4795d151a',
    'паровая камера',
    'CONCEPT',
    '{"properties": ["нагрев воды", "преобразование тепла в пар", "эффективность работы", "температура и давление пара", "механизация процесса"]}'::jsonb,
    'Паровая камера — это ключевой элемент парового двигателя, где происходит нагрев воды до состояния пара. Она обеспечивает эффективное преобразование тепловой энергии в механическую энергию.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8b01b098-00ad-4f59-b05e-fabf087afc20',
    'вихревой генератор',
    'CONCEPT',
    '{"properties": ["использует поток воздуха или жидкости", "основан на принципе индукции", "включает вихриволокач как ключевой компонент", "эффективен при высокой скорости потока", "можно использовать для возобновляемых источников энергии"]}'::jsonb,
    'Вихревой генератор – это устройство, которое преобразует энергию потока воздуха или жидкости в электрическую энергию с использованием принципа индукции. Основной компонент этого устройства – вихриволокач, который создает электромагнитное поле, когда вращается.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bdb25399-7892-4394-a42f-db97aeb245b0',
    'катушки',
    'CONCEPT',
    '{"properties": ["намотка провода", "индуктивность", "сопротивление", "максимальная мощность"]}'::jsonb,
    'Катушка — это электрический компонент, состоящий из провода, сплетенного или намотанного вокруг центрального стержня. Она используется для преобразования электрического тока в магнитное поле и наоборот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '169db760-820a-4d37-ab30-2ca9c58155d5',
    'Полупроводник с n-проводимостью',
    'CONCEPT',
    '{"properties": ["Добавление донорных уровней", "Увеличение числа свободных электронов", "Низкое сопротивление", "Повышенная проводимость", "Ответственность за n-типа полупроводников"]}'::jsonb,
    'Полупроводник с n-проводимостью является типом полупроводника, где добавление донорных уровней в запрещенную зону позволяет легионерам (электронам) легко присоединиться к валентному слою, увеличивая число электронов и снижая сопротивление материала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f879d0d3-73b0-49ab-9042-a55fb6d3bbcc',
    'антеннная система',
    'CONCEPT',
    '{"properties": ["диапазон частот", "Увеличение", "направленность", "поляризация", "полоса пропускания"]}'::jsonb,
    'Антенная система предназначена для приема и передачи радиосигналов, обеспечивая эффективное распространение информации в空气中或空间中。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '64bd3d96-2bb3-4bdf-862f-cee6ea56c122',
    'Электрогенератор',
    'CONCEPT',
    '{"properties": ["мощность", "эффективность", "тип топлива", "шумность"]}'::jsonb,
    'Электрогенератор — это устройство, преобразующее механическую энергию в электрическую. Он может работать от различных типов топлива или быть автономным источником питания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '34792530-738f-452f-adb2-e341af74a4e0',
    'силовой агрегат',
    'CONCEPT',
    '{"properties": ["тип энергоносителя", "мощность", "эффективность", "вес"]}'::jsonb,
    'Силовой агрегат - это комплексная система, предназначенная для преобразования энергии из различных источников в механическую работу или электричество. Он может быть основан на внутреннем сгорании топлива, газотурбинном, водомоторном или электрическом принципе работы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a8f26333-d025-4338-b170-27ad2c397ba5',
    'тепловыделение',
    'CONCEPT',
    '{"properties": ["температура", "скорость теплообмена", "материал поверхности", "поверхностная площадь", "конвекция"]}'::jsonb,
    'Тепловыделение — это процесс отдачи тепла из системы или объекта окружающей среде. Этот процесс играет ключевую роль в охлаждении технических устройств и систем, предотвращая перегрев и повреждения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '54541396-891d-4b6e-bfa5-90a9e7bc4ef9',
    'подавать исходные нити',
    'CONCEPT',
    '{"properties": ["подключение нитей", "распределение нагрузки", "компактность", "прочность соединений", "комплектация стандартными нитями"]}'::jsonb,
    'Концептуальный узел «подавать исходные нити» предназначен для обеспечения начального подключения и распределения нитей в системе. Этот узел играет ключевую роль в установке основных соединений, которые затем могут быть использованы для передачи данных или энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd654e540-9b84-4eb6-a7c4-6c9afc23e410',
    'усилитель сигнала',
    'CONCEPT',
    '{"properties": ["повышение уровня сигнала", "эффективность усиления", "диапазон частот работы", "энергопотребление", "температурный диапазон"]}'::jsonb,
    'Усиливающий узел используется для повышения уровня сигнала, что позволяет улучшить его качество и дальность передачи. Этот компонент может быть применен в различных системах связи, от радиосвязи до телекоммуникаций.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '43244739-6023-4536-9482-bcbee8a08d42',
    'асинхронный мотор',
    'CONCEPT',
    '{"properties": ["простая конструкция", "высокая надежность", "широкое применение"]}'::jsonb,
    'Асинхронный мотор — это тип электрического двигателя, работающего на основе синхронного вращения создаваемого током статора и вращения индуктивно созданного в обмотках ротора. Он широко используется благодаря своей простоте конструкции и надежности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0e7a345c-64a8-406f-bb6c-4c95151d195a',
    'усиление звука рупором',
    'CONCEPT',
    '{"properties": ["форма рупора", "размеры", "эффективность усиления", "частотный диапазон", "тип"]}'::jsonb,
    'Усиление звука рупором заключается в использовании конусов или трубок для фокусирования и усиления звуковых волн, что повышает громкость и качество воспроизведения звука. Эффективность этого метода зависит от формы и размеров рупора, а также от частоты звуковой волны.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '05eb6050-a64f-4389-803f-bdf113d03241',
    'Реактивная турбина',
    'CONCEPT',
    '{"properties": ["Поток газа или пара под высоким давлением", "Конструкция лопаток ротора и статора", "Высокоэффективное преобразование энергии", "регулируемая выходная мощность", "Подходит для выработки электроэнергии и привода."]}'::jsonb,
    'Реактивная турбина — это тип турбины, которая преобразует энергию пара или газа в механическую работу. Она состоит из статорных и роторных лопаток, которые поворачиваются под воздействием потока газов, образуя высокую скорость и давление.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '17cc243c-fd6c-4739-b96d-aa99a20a13dd',
    'Топливный бак',
    'CONCEPT',
    '{"properties": ["объем", "материал", "защита от утечек", "температурный диапазон", "системы безопасности"]}'::jsonb,
    'Топливный бак предназначен для хранения топлива в автомобиле или другом транспортном средстве, обеспечивая надежное питание двигателя. Он также может содержать системы для предотвращения взрыва и утечек.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '19546c24-be80-4dbc-bffd-3c80671a6d60',
    'система обратной связи',
    'CONCEPT',
    '{"properties": ["реагирование на изменения", "коррекция ошибок", "стабилизация процессов", "оптимизация производительности", "постоянный мониторинг"]}'::jsonb,
    'Система обратной связи – это механизм, который позволяет мониторить и корректировать работу системы или процесса в реальном времени на основе получаемых данных. Она обеспечивает стабильность и оптимизацию операций путем сравнения текущего состояния с целевым и принятия мер для достижения согласованности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3f1ef83f-4923-4eee-8c2f-9124a320d9e4',
    'редуктор',
    'CONCEPT',
    '{"properties": ["передаточное отношение", "эффективность", "грузоподъемность", "уровень шума"]}'::jsonb,
    'Редуктор — это механический или электрический узел, который используется для снижения скорости вращения входного вала и увеличения момента силы выходного вала. Он применяется в различных инженерных системах для повышения эффективности работы机械设备减速器是一种用于降低输入轴速度并增加输出轴扭矩的机械或电气部件。它被广泛应用于各种工程系统中，以提高工作效率。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd772f89c-589e-448e-9aa4-cb64c3533948',
    'синхронный мотор',
    'CONCEPT',
    '{"properties": ["постоянная скорость вращения", "высокая точность работы", "использование постоянной или переменной магнитной полярности", "эффективное использование энергии", "простота управления"]}'::jsonb,
    'Синхронный мотор — это электрический двигатель, который работает на постоянной скорости вращения, определяемой частотой входного тока. Он используется для точного регулирования скорости вращения и обеспечения высокой точности работы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '21d92399-d201-4dea-9624-b24f934bda6a',
    'Пневмомотор',
    'CONCEPT',
    '{"properties": ["использование сжатого воздуха", "преобразование давления в механическую энергию", "простота конструкции", "низкий уровень шума"]}'::jsonb,
    'Пневмомотор — это устройство, преобразующее давление сжатого воздуха в механическую работу. Он состоит из компрессора для создания высокого давления воздуха и цилиндровой системы для выполнения рабочего хода.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '5b82e04d-2d69-4847-a66e-5a0f6a4de081',
    'Управляемая цепь',
    'CONCEPT',
    '{"properties": ["сигнал управления", "состояние цепи (открытое/закрытое)", "эффективность передачи тока", "скорость отклика", "максимальный ток"]}'::jsonb,
    'Управляемая цепь представляет собой электронную схему, которая позволяет контролировать прохождение тока через нее в зависимости от сигнала управления. Она используется для создания различных цифровых и аналоговых устройств, таких как реле или транзисторные драйверы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'e1efbda2-a626-44cf-98d9-fd827e436338',
    'режущий механизм',
    'CONCEPT',
    '{"properties": ["точность резки", "максимальная толщина материала", "скорость работы", "тип используемого материала для режущего инструмента", "система охлаждения"]}'::jsonb,
    'Режущий механизм - это устройство, предназначенное для разрезания материалов или объектов с высокой точностью и эффективностью. Обычно включает режущий инструмент, приводные элементы и системы охлаждения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '66a6c1ab-f165-417a-9ef5-fed5445545c4',
    'рычаг',
    'CONCEPT',
    '{"properties": ["положение опоры", "соотношение длинн плеч рычага", "эффективность", "Применение широко распространено", "Можно изменить направление силы"]}'::jsonb,
    'Рычаг — это простое механическое устройство, которое усиливает силу, приложенную к одному концу рычага, передавая её на другой конец через точку опоры, тем самым обеспечивая экономию усилий. Он широко используется в различных инженерных проектах и ​​в повседневной жизни.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd32afe78-0098-4328-bf10-6b2ac119580d',
    'статор',
    'CONCEPT',
    '{"properties": ["неподвижность", "создание магнитного поля", "состоит из обмоток провода", "имеет железный сердечник", "важен для передачи мощности"]}'::jsonb,
    'Статор является неподвижной частью электрического мотора или генератора, который создает магнитное поле для приведения в движение трансформаторных катушек. Он состоит из обмоток провода на железном сердечнике и играет ключевую роль в передаче мощности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '770048b3-ac51-4f99-98b1-af1aae24d0ee',
    'механический счетчик',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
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
    '3993bce9-d339-4045-aaf1-2187a8b26717',
    'самоподдерживающаяся рама',
    'CONCEPT',
    '{"properties": ["геометрическая стабильность", "минимизация нагрузок на опоры", "эстетическая привлекательность", "эффективное использование материалов"]}'::jsonb,
    'Самоподдерживающаяся рама — это инженерная конструкция, способная удерживать себя без дополнительной опоры благодаря собственному геометрическому и материальному составу. Такие рамы часто используются в архитектуре для создания уникальных и функциональных пространств.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8b52fe17-1d0f-46ac-880d-577125748f0a',
    'канал ствола',
    'CONCEPT',
    '{"properties": ["перемещение в вертикальной плоскости", "использование кабин для транспортировки людей или грузов", "электрическое лифтовое оборудование", "система управления и безопасности", "комплексная интеграция с другими системами здания"]}'::jsonb,
    'Канал ствола — это транспортная система, предназначенная для перемещения людей или грузов в вертикальном направлении. Она состоит из одного или нескольких кабин, поднимаемых и опускаемых по путям на основе электрического лифтового оборудования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '25a2d06a-c4eb-4066-8072-ddaf01aa61b4',
    'механизм воспламенения',
    'CONCEPT',
    '{"properties": ["инициация горения", "эффективность искры", "температура нагрева", "устойчивость к перегрузкам", "компактность"]}'::jsonb,
    'Механизм воспламенения представляет собой устройство или систему, предназначенную для инициирования горения топлива. Обычно это включает в себя спarker, свечи зажигания или аналогичные компоненты, которые создают искру или нагревание для начала процесса сгорания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '33a52e13-eec0-42a5-93cf-2190d613ae79',
    'вентилятор',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
    'Концептуальный узел: вентилятор',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '504cefb0-93d6-4720-858e-c4045f059c06',
    'напряжение',
    'CONCEPT',
    '{"properties": ["единица измерения (вольты)", "потенциальная энергия заряда", "сила электрического поля", "максимальное допустимое значение", "тип напряжения (например, постоянное или переменное)"]}'::jsonb,
    'Напряжение — это мера силы электрического поля, измеряемая в вольтах. Оно определяет потенциальную энергию единицы заряда и является ключевым параметром в электротехнических системах, влияющим на работу электронных устройств и системы передачи энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7ecd73ed-128f-4832-b5e1-8d6dcba75027',
    'паровая труба',
    'CONCEPT',
    '{"properties": ["Материал изготовления", "Давление сопротивления", "Температурный диапазон", "Изоляция", "Прочность"]}'::jsonb,
    'Паровая труба — это металлический канал, предназначенный для передачи горячего пара от источника нагрева к месту использования. Она обеспечивает безопасную транспортировку пара при высоких температурах и давлениях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '687d6030-c93f-4604-b9df-9e16c0627898',
    'котел',
    'CONCEPT',
    '{"properties": ["Тип топлива", "Мощность", "Эффективность", "Материал корпуса"]}'::jsonb,
    'Котел — это устройство для нагрева воды или другого теплоносителя до определенной температуры с последующим подачей его в систему отопления, горячего водоснабжения или промышленное оборудование.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c9975190-eaa3-46d6-8f4a-8e0982e8d614',
    'Электронная панель',
    'CONCEPT',
    '{"properties": ["измерение параметров", "управление процессами", "отображение информации", "коммуникация с другими устройствами", "защита данных"]}'::jsonb,
    'Электронная панель представляет собой интерфейс для управления и отображения информации в различных системах, таких как промышленные установки или бытовые устройства. Она обеспечивает взаимодействие пользователя с техническими системами через графический интерфейс.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2f2bf241-ba60-4b34-890a-ad306c203a70',
    'микросounder',
    'CONCEPT',
    '{"properties": ["компактный размер", "высокая точность измерений", "быстрая скорость работы", "функциональность в различных условиях", "возможность беспроводной передачи данных"]}'::jsonb,
    'Микросounder — это компактное устройство для измерения глубины, которое использует ультразвуковые сигналы для определения расстояния до объекта под водой с высокой точностью и скоростью.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'aed8c3b7-70bd-4490-a665-636f5795f4b3',
    'магнитное поле',
    'CONCEPT',
    '{"properties": ["создаётся из-за движения электронов", "влияет на другие магнитные объекты", "имеет направление", "можно обнаружить с помощью компаса", "имеет линии магнитного поля"]}'::jsonb,
    'Магнитное поле — это область пространства вокруг магнита или электрического тока, где можно обнаружить влияние магнитной силы. Это поле создается благодаря движению электронов и проявляется в виде линий магнитного поля.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4a85ada5-d636-4f65-9553-767231a997c2',
    'механические счетные палочки',
    'CONCEPT',
    '{"properties": ["содержат палочки", "используются на доске", "подходят для выполнения арифметических операций", "доступны в различных размерах"]}'::jsonb,
    'Механические счетные палочки, также известные как абаки или русские калькуляторы, представляют собой древнюю систему счета с помощью специальных палочек на доске. Они используются для выполнения арифметических операций путем перемещения и группировки палочек.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2b201a61-fdd0-4baa-979f-30d79736bdea',
    'прицел',
    'CONCEPT',
    '{"properties": ["расширить горизонт", "Увеличить точность", "адаптивная фокусировка", "адаптивная фокусировка", "Легкий и прочный"]}'::jsonb,
    'Прицел — это устройство для точного определения направления стрельбы или выстрела, которое может быть интегрировано в оружие или отдельно стоящим прибором. Он обеспечивает увеличение поля зрения и улучшение точности прицеливания.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0349e519-2985-4750-8d19-46200aeef650',
    'двигатель',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
    'Концептуальный узел: двигатель',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7bd78144-2d77-4a49-9d8b-0de83cda1e17',
    'крылья',
    'CONCEPT',
    '{"properties": ["аэродинамическая форма", "подъемная сила", "управляемость", "тип"]}'::jsonb,
    'Крылья — это аэродинамические поверхности, предназначенные для обеспечения подъемной силы и управления полетом летательных аппаратов. Они состоят из спанеля (широкости крыла) и хвоста (его длины), обеспечивающих стабильность и управляемость.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2cda81bd-00f7-497b-9a1a-0808a822fa42',
    'Разгоняющая решетка',
    'CONCEPT',
    '{"properties": ["Ускорение заряженных частиц", "Электрическое поле для ускорения", "Высокая точность управления потоком частиц", "Материалы износостойкие", "Высокая эффективность"]}'::jsonb,
    'Разгоняющая решетка - это устройство, которое используется для ускорения частиц до высоких энергий в процессе ядерных исследований и медицины. Оно создает поток заряженных частиц с помощью электрического поля.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6c0f5004-417b-4cde-9d07-e1f54891ca08',
    'Магнитный ротор',
    'CONCEPT',
    '{"properties": ["содержит магнитный материал", "вращается вокруг оси", "используется для генерации электричества или передачи механической энергии", "имеет постоянные или сменные магниты", "работает на основе физического закона Ампера"]}'::jsonb,
    'Магнитный ротор — это ключевой компонент в электродвигателях и генераторах, состоящий из магнитного материала, который вращается внутри катушки с обмоткой для создания тока или под воздействием внешнего тока для преобразования энергии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f2652636-416b-4729-b9e5-02a0a33c83a8',
    'сжимаемый газ',
    'CONCEPT',
    '{"properties": ["сжимаемость", "температура критического состояния", "давление критического состояния", "тепловая энергия"]}'::jsonb,
    'Сжимаемый газ представляет собой состояние вещества, которое может быть сжато и распределяемо под давлением в контейнере. Это состояние часто используется для хранения и транспортировки газов при низкой температуре или высоком давлении.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '833fa44f-2b95-40a0-b8f9-c17e4edefd0a',
    'вакуумная транзисторная трубка',
    'CONCEPT',
    '{"properties": ["вакуумное пространство", "контрольный эффект сетки", "высокая мощность", "длительная жизнь"]}'::jsonb,
    'Вакуумная транзисторная трубка — это электронный компонент, использующий вакуум для обеспечения работы электронных пучков. Она состоит из катода, анода и сетки, которые контролируют поток электронов между катодом и анодом.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2eff29a1-df26-4b54-8255-8f432e162042',
    'пневматический двигатель',
    'CONCEPT',
    '{"properties": ["работает от сжатого воздуха", "применяется в промышленности", "высокая точность управления движением", "низкий уровень шума", "экологически чистый"]}'::jsonb,
    'Пневматический двигатель — это устройство, преобразующее энергию сжатого воздуха в механическую работу. Он работает на основе принципов гидродинамики и компрессии воздуха для производства движения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '629816ba-0a75-4c97-bf65-3bbf521221a2',
    'нить накаливания',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
    'Концептуальный узел: нить накаливания',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0006d5e8-fd14-4468-83ee-6d2658b04854',
    'аналоговые реле',
    'CONCEPT',
    '{"properties": ["Переключение на основе аналоговых сигналов", "Высокая точность и стабильность", "Многофункциональность", "Устойчивость к электромагнитному излучению", "Долгий срок службы"]}'::jsonb,
    'Аналоговые реле представляют собой устройства, которые могут переключать электрические цепи на основе изменения параметров аналогового сигнала, таких как напряжение или ток. Они используются для контроля и регулирования различных процессов в системах управления и автоматизации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '292963fd-38c7-4aa7-948d-ce27e857fe02',
    'Реактивный насос',
    'CONCEPT',
    '{"properties": ["самовозбуждение потока", "высокая скорость работы", "эффективность при турбулентности", "возможность работы без привода", "высокий напор"]}'::jsonb,
    'Реактивный насос — это тип насоса, который использует турбулентность потока для создания дополнительного напора. Он эффективен при высоких скоростях и может работать без привода от двигателя, благодаря самовозбуждению потока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8d73f69a-68d2-4116-8fb4-9b0ad0428bc4',
    'механизм вращения',
    'CONCEPT',
    '{"properties": ["преобразование движений", "передача силы", "эффективность", "максимальная нагрузка", "скорость вращения"]}'::jsonb,
    'Механизм вращения — это устройство, предназначенное для преобразования прямолинейного движения в вращательное или наоборот. Он может быть использован в различных инженерных системах для передачи силы и движения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '0d6896ad-8308-496d-8481-01551ec77d63',
    'шестерни',
    'CONCEPT',
    '{"properties": ["зубчатая форма", "число зубьев", "модуль", "широкий диапазон передаваемой мощности", "выносливость"]}'::jsonb,
    'Шестерня — это зубчатый механизм, используемый для передачи механической энергии между двумя или более вращающимися элементами. Она состоит из ряда зубьев, расположенных на цилиндрической поверхности и предназначенных для взаимодействия с зубьями другой шестерни.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '70eca802-ed40-49a2-a674-cb8ad8119c23',
    'score',
    'CONCEPT',
    '{"properties": ["Оценочные критерии", "Диапазон оценок", "Механизм динамической регулировки", "Исторические записи данных", "Взвешивание"]}'::jsonb,
    'Узел ''score'' представляет собой концептуальный элемент, используемый для оценки или ранжирования различных параметров системы. Он может интегрироваться в различные технические структуры для анализа эффективности и оптимизации процессов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '92d85358-aa5d-4707-94c2-d76964a8a06c',
    'полупроводник',
    'CONCEPT',
    '{"properties": ["Диэлектрическая проницаемость", "Регулируемые электронные свойства", "Хорошая теплопроводность", "Высокая мобильность носителей", "Наличие запрещенной зоны"]}'::jsonb,
    'Полупроводник — это материал проводимость которого, находящаяся между проводимостью проводника и изолятора, широко используется в электронных устройствах для управления потоком электрического тока. Эти материалы имеют решающее значение для полупроводниковой технологии и составляют основу современной электроники..',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '53488782-9c7b-4994-be75-c99102f61aff',
    'Вентилятор',
    'CONCEPT',
    '{"properties": ["тип двигателя", "скорость вращения", "мощность", "тихий режим работы", "материал корпуса"]}'::jsonb,
    'Вентилятор — это устройство для перемещения воздуха, которое может использоваться для охлаждения или вентиляции. Он работает путем притяжения или отталкивания воздуха с помощью вращающегося лопастного колеса.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ad6a06f2-ea47-47e5-b0ab-93d03acb2de4',
    'Топливный насос',
    'CONCEPT',
    '{"properties": ["Высокое давление", "Эффективность подачи", "Материалы конструкции", "Тип насоса (пiston, gear, etc.)", "Контрольная система"]}'::jsonb,
    'Топливный насос является ключевым компонентом системы подачи топлива в автомобильных и авиационных двигателях, отвечающим за перекачивание топлива из бака под высоким давлением для обеспечения стабильного поступления топлива в двигатель.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'eec22238-97c9-43cd-ad2c-9542e7758978',
    'труба с водой',
    'CONCEPT',
    '{"properties": ["Материал изготовления", "Диаметр", "Толщина стенки", "Внутреннее покрытие"]}'::jsonb,
    'Труба с водой представляет собой систему для транспортировки жидкости, обычно используемую в питьевых или промышленных целях. Она может быть сделана из различных материалов, таких как металл, пластик или керамика, и имеет внутреннее покрытие, предотвращающее коррозию и улучшающее качество воды.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '9d689e7c-3087-4041-83a6-afba1171b99d',
    'сверхширокополосный фильтр',
    'CONCEPT',
    '{"properties": ["широкий проходной диапазон", "высокая линейность", "высокая стабильность", "низкое селективное действие"]}'::jsonb,
    'Сверхширокополосный фильтр (SWPF) предназначен для выборочного прохождения широкого диапазона частот, обычно превышающего десятки килогерц. Он используется в различных приложениях, где требуется высокая точность и линейность передачи по всему полю частот.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '8d70d4a6-92c2-4df8-a952-38ab8673e0e2',
    'Квантовая коммуникация',
    'CONCEPT',
    '{"properties": ["безопасность", "быстродействие", "непрерывная передача", "квантовая фокусировка", "квантовое скрытное состояние"]}'::jsonb,
    'Квантовая коммуникация представляет собой передачу информации с использованием квантовых систем, таких как квантовые биты или фotonты. Этот метод обеспечивает необратимую трансляцию информации и высокую степень безопасности благодаря принципам квантовой механики.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '41dc30b2-09e5-4204-b394-e80c986f0f16',
    'Электронная цепь',
    'CONCEPT',
    '{"properties": ["Электрические компоненты", "Схема соединения", "Ток", "Напряжение", "Частота"]}'::jsonb,
    'Электронная цепь представляет собой последовательность электрических компонентов, соединенных между собой для передачи и преобразования энергии. Она может быть простой или сложной, в зависимости от функциональных требований и задач, решаемых системой.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a136a5e8-b06a-4950-8b5f-a94740fc641e',
    'сигнальный выход',
    'CONCEPT',
    '{"properties": ["тип", "тип сигнала", "уровень напряжения", "грузоподъемность", "время отклика"]}'::jsonb,
    'Сигнальный выход — это элемент системы, который генерирует или передает сигналы для управления другими устройствами или системами. Он может быть активным или пассивным и часто используется для отображения состояния системы или вызова действия.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd684faea-4963-4385-bb85-4c10dcf186f9',
    'ротор',
    'CONCEPT',
    '{"properties": ["вращение вокруг оси", "связан с энергией", "применяется в генераторах", "часть компрессоров и турбин", "допускает изменение размеров"]}'::jsonb,
    'Ротор — это цилиндрический или конический элемент, который вращается вокруг своей оси и используется в различных машинах и устройствах для преобразования энергии. Он играет ключевую роль в генераторах электричества, компрессорах и турбинах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '96882248-051b-4049-a6c6-54af1fd51d8d',
    'аналогия',
    'CONCEPT',
    '{"properties": ["сравнительный анализ", "применение к инженерным задачам", "помощь в решении проблем", "ускорение разработки", "перенос знаний"]}'::jsonb,
    'Аналогия — это концептуальный узел, представляющий собой сравнение двух объектов или процессов для выявления сходств между ними. Этот узел используется в инженерии и техническом проектировании для решения сложных задач путем применения знаний из одной области к другой.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '991f943f-31d0-4707-8fbc-9febda4632aa',
    'модулятор',
    'CONCEPT',
    '{"properties": ["Изменение параметров сигнала", "Входной контрольный сигнал", "Эффективность модуляции", "Устойчивость к помехам", "Спектральная эффективность"]}'::jsonb,
    'Модулятор — это устройство или алгоритм, который изменяет параметры сигнала (например, амплитуды, частоты или фазы) в зависимости от входного контрольного сигнала. Это позволяет кодировать информацию для передачи по каналу связи.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '06b3482f-f8ab-4742-a831-e32d6d3dd284',
    'гидравлический цилиндр',
    'CONCEPT',
    '{"properties": ["механическое преобразование энергии", "высокая точность позиционирования", "большая нагрузочная способность", "возможность многократного использования"]}'::jsonb,
    'Гидравлический цилиндр — это устройство, преобразующее гидравлическую энергию в механическое движение. Он состоит из цилиндрической стойки с поршнем внутри, который перемещается под воздействием жидкости высокого давления.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a6f6cf88-4708-46ad-9d39-9714ba34e25b',
    'световой диод',
    'CONCEPT',
    '{"properties": ["высокая эффективность преобразования света", "долговечность", "низкая энергопотребляемость", "Многоцветное и регулируемое по яркости"]}'::jsonb,
    'Световой диод (LED) — это электронное устройство, которое преобразует электрическую энергию в световую. LED отличается высокой эффективностью и долгим сроком службы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f0bfb630-945c-4fdd-bb7c-f6260375fb2c',
    'Модулятор',
    'CONCEPT',
    '{"properties": ["Тип входного сигнала", "Характеристики выходного сигнала", "диапазон рабочих частот", "Метод модуляции"]}'::jsonb,
    'Модулятор является устройством или программным решением, которое изменяет сигнал или данные таким образом, чтобы они соответствовали определенным требованиям передачи. Он может использоваться для изменения амплитуды, частоты или фазы сигнала в зависимости от применяемой технологии.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bf692810-fbec-49e3-b00e-1d309f7e30ea',
    'угольный котел',
    'CONCEPT',
    '{"properties": ["сжигание угля как основного топлива", "выработка пара или горячей воды", "высокая теплоэффективность", "возможность автоматического управления", "большой объем хранения угля"]}'::jsonb,
    'Угольный котел — это устройство, которое сжигает уголь для нагрева воды или воздуха и производства пара или горячей воды. Он обычно используется в промышленных и коммерческих установках для отопления и генерации тепла.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ff4cd5d9-f6af-4976-ba63-2024c7145234',
    'механизм записи',
    'CONCEPT',
    '{"properties": ["Преобразование данных", "Физическая запись", "Механическое действие", "Электронное управление", "Скорость записи"]}'::jsonb,
    'Механизм записи предназначен для фиксации информации на носитель, такой как диск или бумага. Он включает механические и электронные компоненты для преобразования данных в физические изменения на носителе.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '14e7e475-e703-4b12-ae44-e890b22487f9',
    'рефрижераторный контейнер',
    'CONCEPT',
    '{"properties": ["температура контроля", "энергоэффективность", "системы охлаждения/обогрева", "изоляция", "размеры и габариты"]}'::jsonb,
    'Рефрижераторный контейнер - это специализированный тип контейнера, предназначенный для перевозки грузов при определенной температуре. Он оснащен системами охлаждения и обогрева, обеспечивающими сохранность продуктов питания, лекарственных препаратов и других материалов чувствительных к температурным изменениям.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '3cbaa186-62e5-4370-9a40-edfdad5d56ce',
    'Микроволновая антенна',
    'CONCEPT',
    '{"properties": ["высокая направленность", "компактные размеры", "широкий диапазон частот", "высокая эффективность передачи данных", "точное управление направлением"]}'::jsonb,
    'Микроволновая антенна — это специализированное устройство для передачи и приема радиоволн в диапазоне микроволн, используемое в различных системах связи и навигации. Она обеспечивает высокую направленность и точность передачи данных благодаря своей компактной форме и специфической геометрической структуре.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '952413a4-e676-4742-8395-ec2431f5263f',
    'лампа накаливания',
    'CONCEPT',
    '{"properties": ["нагревание проводника", "использование редкого газа для изоляции", "высокая температура", "электрический источник света", "простота конструкции"]}'::jsonb,
    'Лампа накаливания — это электрический источник света, содержащий проводник (обычно титан или осмий) в закрытом и атмосфероизолированном сосуде с редким газом. Она работает путем нагревания проводника до высокой температуры при прохождении через него электрического тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1e6f0f33-c5a1-416c-94c4-2f233870d709',
    'Флуоресцентный материал',
    'CONCEPT',
    '{"properties": ["поглощение света", "излучение света", "свечение под определенным спектром света", "высокая эффективность энергопотребления", "прочная структура"]}'::jsonb,
    'Флуоресцентный материал — это тип вещества, который поглощает свет одного спектра и излучает его в другом, создавая эффект свечения. Такие материалы широко используются в освещении, рекламе и медицине благодаря своей способности преобразовывать видимый свет в более длинные волны.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'db3f3225-a1d8-4d35-b2d9-dacd85742de0',
    'Полупроводник',
    'CONCEPT',
    '{"properties": ["Энергетическая полоса", "посторонность", "температуро чувствительность", "Нелинейный отклик"]}'::jsonb,
    'Полупроводник — это материал с полупроводниковыми свойствами, или диэлектрическая проводимость, относятся к способности электронов в полупроводниковом материале перемещаться между валентной и проводимой полосами в пределах его зонной структуры. Это свойство позволяет использовать их в производстве различных электронных устройств, таких как диоды, транзисторы и солнечные элементы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'a5efae61-b2ce-48ed-a39e-b4ce3621c2f6',
    'аммиак',
    'CONCEPT',
    '{"properties": ["разделение на кристаллы или жидкость", "токсичность", "реактивность с кислородом", "холодное охлаждающее средство"]}'::jsonb,
    'Аммиак — химическое соединение азота и водорода, широко используемое в сельском хозяйстве для производства удобрений. Также применяется в промышленности для производства пластиков, фармацевтических препаратов и химических реагентов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6734a9fb-ccd8-4dd7-9ace-0fa413d2645a',
    'Аmplификатор',
    'CONCEPT',
    '{"properties": ["Увеличить амплитуду сигнала", "Сохранять частоту неизменной или почти неизменной", "Предоставить стабильный усиление", "имеет определенные ограничения по пропускной способности", "Может вызвать искажение"]}'::jsonb,
    'Аmplификатор — это устройство, предназначенное для увеличения амплитуды электрического сигнала без значительного изменения его частоты. Этот процесс обеспечивает улучшенную передачу и воспроизведение сигнала.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'ace58dfa-89cb-4b30-ae95-1b7c7e9b8257',
    'табулатурный лист',
    'CONCEPT',
    '{"properties": ["строки", "столбцы", "инструмент", "ноты", "позиции"]}'::jsonb,
    'Табулатурный лист — это документ, используемый для представления музыкальных нот в табулатурной системе. Он состоит из строк и столбцов, где строки соответствуют струнам инструмента, а столбцы показывают позиции пальцев на струнах или ноты.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'fc2a38c7-a7f4-4d27-84e8-a2362aeec3f5',
    'диск ротационный',
    'CONCEPT',
    '{"properties": ["материал", "диаметр", "диапазон скорости вращения", "грузоподъемность", "поверхностная обработка"]}'::jsonb,
    'Диск ротационный — это круглая твердая деталь, которая вращается вокруг своей оси и используется для передачи крутящего момента или как элемент управления. Обычно изготавливается из металлов или композитных материалов для обеспечения прочности и долговечности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '558109b0-3535-40fd-a1a0-3d875594b109',
    'удлиненная шланг',
    'CONCEPT',
    '{"properties": ["длина", "материал", "пропускная способность", "сопротивление деформации"]}'::jsonb,
    'Удлиненный шланг является техническим элементом, используемым для увеличения длины существующего шланга без изменения его функциональности. Он обычно применяется в системах сжатого воздуха или гидравлики для расширения зоны обслуживания оборудования.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '11b3d999-9f84-48df-b23e-9575dc54587c',
    'транзистор',
    'CONCEPT',
    '{"properties": ["Биполярный", "Эффект транзистора на полупроводнике", "Высокая входная импеданса", "Увеличение", "скорость включения/выключения"]}'::jsonb,
    'Транзистор — это электронное управляющее устройство, используемое для усиления или переключения электронных сигналов и электрической энергии. Он состоит из базовой области, эмиттера и коллектора и может управлять большим током посредством небольшого изменения тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c2f4b5e8-4a23-4de6-ad80-cb2ccdca33f9',
    'Пневматический клапан',
    'CONCEPT',
    '{"properties": ["работает на сжатом воздухе", "имеет регулируемые параметры открытия/закрытия", "высокая точность управления", "доступен в различных размерах и давлениях", "высокая надежность и долговечность"]}'::jsonb,
    'Пневматический клапан — это устройство, которое использует сжатый воздух для управления открытием и закрытием потока газа или жидкости. Он широко применяется в промышленных системах для автоматизации процессов и контроля потоков.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '829883b6-956d-4830-91d2-e59b42fba9f6',
    'система рычагов',
    'CONCEPT',
    '{"properties": ["механизация усилий", "передача момента", "уменьшение усилия", "усилительная функция", "предельно-допустимые нагрузки"]}'::jsonb,
    'Система рычагов представляет собой компонент механической конструкции, который используется для передачи силы и момента. Она позволяет уменьшить усилие при подъеме тяжелых объектов или увеличить момент воздействия.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4932dec5-dfe3-45ad-a752-03ed250d8c1e',
    'analogy',
    'CONCEPT',
    '{"properties": ["сравнение", "выявление сходств и различий", "применение известных решений", "инновационное мышление", "оптимизация процессов"]}'::jsonb,
    'Узел ''analogy'' представляет собой концептуальную модель, которая сравнивает два или более объектов или процессов для выявления сходств и различий. Этот узел широко используется в инженерии для решения сложных задач путем применения аналогий из уже известных решений.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '4539a9dc-621e-4715-ab5d-d47fa2f09ceb',
    'механический привод',
    'CONCEPT',
    '{"properties": ["передача движения", "преобразование энергии", "высокая надежность", "простота конструкции", "широкий диапазон применения"]}'::jsonb,
    'Механический привод — это система передачи движения от источника энергии к рабочему органу, обычно включая валы, шестерни и ремни. Он обеспечивает преобразование и передачу механической энергии для выполнения различных задач.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'acd9bb59-073c-4c62-920e-1ba049b7bf36',
    'удлиненная трубка',
    'CONCEPT',
    '{"properties": ["материал", "способ подключения", "Диаметр внутренней поверхности не изменяется", "Длина переменная", "температура и давление, при которых применимы"]}'::jsonb,
    'Удлиненная трубка - это технический элемент, используемый для увеличения длины трубопровода без изменения его диаметра. Она применяется в различных отраслях, включая нефтегазовую и химическую промышленность, для обеспечения эффективного перемещения жидкостей или газов.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '35934ca6-42e1-4b51-9962-7a38073ec900',
    'компрессор',
    'CONCEPT',
    '{"properties": ["тип", "коэффициент давления", "эффективность", "Потребляемая мощность", "сжатие"]}'::jsonb,
    'Компрессор — это устройство для повышения давления газа или жидкости путем сжатия. Он используется в различных отраслях, таких как химическая промышленность, нефтегазовая индустрия и холодильное оборудование.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b4e8481d-0884-4492-adb2-70acfef7a341',
    'механизм блокировки',
    'CONCEPT',
    '{"properties": ["безопасность", "надежность", "Обратимость", "адаптивность"]}'::jsonb,
    'Механизм блокировки представляет собой систему, предназначенную для предотвращения нежелательного доступа или действия в технической системе. Он может быть физическим (например, замки) или цифровым (например, пароли и ключевые коды).',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '00ff9912-81be-4040-ba46-0e3d5f1ca22e',
    'статор с катушками',
    'CONCEPT',
    '{"properties": ["Цельный ротор с обмоткой является ключевой частью электродвигателя или генератора", "Создать магнитное поле для приведения в движение ротора", "Ток создает магнитное поле и электрическое поле.", "Структура включает несколько магнитных зубцов.", "Удобство установки и обслуживания"]}'::jsonb,
    'Статор с катушками является ключевой частью электромотора или генератора, состоящий из обмотанных проводом зубцов, которые создают магнитное поле при прохождении через них тока.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'aeea1766-9c26-4c2a-a429-7832a20c263f',
    'воздушная турбина',
    'CONCEPT',
    '{"properties": ["вращение ротора", "эффективность преобразования энергии", "максимальная скорость вращения", "температура входного воздуха", "материалы конструкции"]}'::jsonb,
    'Воздушная турбина — это механический двигатель, преобразующий энергию сжатого и разреженного воздуха в механическую работу. Она состоит из статора и ротора, где ротор вращается под воздействием потока воздуха.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b1e204f8-f30a-4db8-b47b-6830e2ab4384',
    'Топливная система',
    'CONCEPT',
    '{"properties": ["Хранение топлива", "Фильтрация топлива", "Регулировка давления топлива", "Подача топлива к двигателю"]}'::jsonb,
    'Топливная система обеспечивает подачу топлива к двигателю для его работы, включая хранение, фильтрацию и регулировку давления топлива.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2e5c8960-e760-4c4b-8083-5893598f616b',
    'саморегулирующийся тормоз',
    'CONCEPT',
    '{"properties": ["Автоматическая корректировка параметров", "Оптимизация тормозного процесса", "Улучшенная безопасность", "Экономичность использования энергии", "Минимизация износа"]}'::jsonb,
    'Саморегулирующийся тормоз — это система, которая автоматически корректирует свои параметры в зависимости от нагрузки и условий эксплуатации для обеспечения оптимального уровня торможения. Такая система позволяет улучшить безопасность и эффективность работы механизмов без постоянного вмешательства оператора.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '64b36603-bd29-47d8-8660-18262ea310f2',
    'вращение вала',
    'CONCEPT',
    '{"properties": ["материал", "диапазон скорости вращения", "несущая способность по крутящему моменту", "эффективность"]}'::jsonb,
    'Концептуальный узел «вращение вала» представляет собой механическую систему, предназначенную для передачи крутящего момента и обеспечения вращательного движения. Он обычно состоит из вала с редуктором или приводом, который управляет скоростью вращения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '44361290-bdf4-41c0-9dd4-426d2016a5ca',
    'магнитный поток',
    'CONCEPT',
    '{"properties": ["интенсивность", "ориентация", "плотность линий", "тесла-метры", "проницаемость"]}'::jsonb,
    'Магнитный поток представляет собой линии магнитного поля, которые проходят через определенную площадь и характеризуют интенсивность магнитного поля в данной области. Он играет ключевую роль в понимании взаимодействия между магнитными материалами и электрическими токами.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '1c7d82db-d5fd-4716-9841-f506ef4c6dc1',
    'колесо с зубцами',
    'CONCEPT',
    '{"properties": ["компонент технической системы"]}'::jsonb,
    'Концептуальный узел: колесо с зубцами',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '69ea5906-1dc5-4460-92db-1b59fe3d661f',
    'угольная печь',
    'CONCEPT',
    '{"properties": ["эффективность сгорания угля", "температурный диапазон нагрева", "системы выделения тепла", "уровень выбросов загрязняющих веществ", "максимальная мощность"]}'::jsonb,
    'Угольная печь — это устройство для сжигания угля, которое используется для нагрева помещений или производства тепловой энергии. Она обеспечивает эффективное преобразование твердого топлива в тепло и может быть оснащена системами для снижения выбросов загрязняющих веществ.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '05e9c2a4-6a3f-4355-8b2a-b688d7e65ebe',
    'паровый клапан',
    'CONCEPT',
    '{"properties": ["Давление срабатывания", "Температурный предел", "Эффективность регулирования", "Безопасность работы", "Максимальное давление"]}'::jsonb,
    'Паровый клапан — это устройство, которое регулирует давление и температуру пара в системе. Он обеспечивает безопасность и эффективность работы паровых систем путем открытия или закрытия потока пара при достижении определенного давления или температуры.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f7950484-c4fc-4d01-9251-ab4ca569fe94',
    'Усилитель тока',
    'CONCEPT',
    '{"properties": ["Увеличение силы тока", "Стабилизация выходного тока", "Высокая эффективность", "Широкий диапазон входных параметров", "Малый размер и вес"]}'::jsonb,
    'Усилитель тока используется для увеличения силы тока в электрической цепи без значительного изменения напряжения. Он применяется в различных приборах и системах для обеспечения стабильности тока или его повышения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b6dea7c7-c2cf-4e59-9c10-59b3d1647137',
    'механизм спуска',
    'CONCEPT',
    '{"properties": ["безопасность", "kontrolirovannost", "системы торможения", "страховочные устройства", "управление скоростью"]}'::jsonb,
    'Механизм спуска предназначен для обеспечения безопасного и контролируемого опускания объекта или человека. Обычно он включает в себя системы торможения, страховки и управления скоростью спуска.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c1a39db3-60e7-4466-9f31-e6bbc9c8f79a',
    'уплотнять рамкой',
    'CONCEPT',
    '{"properties": ["сжатие", "плотность", "компрессия", "эффективность", "функциональность"]}'::jsonb,
    'Уплотнять рамкой — это процесс увеличения плотности или компактности системы путем сжатия или компрессии. Этот метод часто используется в инженерных системах для улучшения функциональности и эффективности, например, при работе с гидравлическими системами или при установке резиновых прокладок.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'f8cb76b9-1201-4849-94ef-6f50c1f00525',
    'энергия сгорания',
    'CONCEPT',
    '{"properties": ["выделение энергии", "температура сгорания", "продукты горения", "эффективность процесса", "тип топлива"]}'::jsonb,
    'Энергия сгорания представляет собой энергию, выделяющуюся при химическом процессе горения топлива в присутствии кислорода. Этот процесс происходит в специальных системах или устройствах, таких как двигатели внутреннегоcombustion или печи.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '2689346f-f03c-4633-92f3-ae17635b7f11',
    'диодный мост',
    'CONCEPT',
    '{"properties": ["симметричность", "выпрямление", "направленность тока", "эффективность", "максимальное напряжение"]}'::jsonb,
    'Диодный мост — это симметричное четырехдиодное устройство, которое используется для преобразования асимметричного напряжения в симметричное или для получения одностороннего полупроводникового выпрямления. Это устройство позволяет проходить только положительные или отрицательные части сигнала, в зависимости от его конфигурации.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '6159b0e4-c788-440b-b9f9-dce172e94d8d',
    'микропроцессорное управление',
    'CONCEPT',
    '{"properties": ["высокая точность", "гибкость настроек", "экономичность", "малый размер", "высокая надежность"]}'::jsonb,
    'Микропроцессорное управление представляет собой систему, которая использует микропроцессоры для контроля и регулирования различных процессов в автоматизированных устройствах или системах. Такие системы обладают высокой точностью и гибкостью в выполнении задач благодаря мощности современных микропроцессоров.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'bd3f260d-ec2c-426e-b42f-3bb7c3d74400',
    'аналоговый счетный механизм',
    'CONCEPT',
    '{"properties": ["механическое или электромеханическое действие", "отображение числовых значений", "использование колесиков или циферблатов", "модульность", "физический интерфейс"]}'::jsonb,
    'Аналоговый счетный механизм — это устройство для механического или электромеханического подсчета и отображения числовых значений. Такие механизмы обычно включают колесики или циферблаты, которые изменяют свое положение с каждым шагом счета.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'b9ea3252-9559-412a-8cc8-7701a2b7b5e8',
    'теплообменник',
    'CONCEPT',
    '{"properties": ["эффективность передачи тепла", "температурный диапазон работы", "механическая прочность", "коррозионная стойкость"]}'::jsonb,
    'Теплообменник — это устройство, предназначенное для передачи тепла между двумя или более потоками жидкостей или газов через тонкостенную конструкцию. Основная функция заключается в эффективном обмене тепловыми энергиями при минимальных потерях.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'c0e2e9b7-5a9b-42be-9dfa-f4452669c661',
    'Инфракрасный датчик',
    'CONCEPT',
    '{"properties": ["чувствительность к температуре", "диапазон обнаружения", "принцип действия на основе инфракрасного излучения", "устойчивость к внешним факторам", "возможность работы в различных условиях освещенности"]}'::jsonb,
    'Инфракрасный датчик используется для обнаружения присутствия объектов на основе излучаемого ими тепла. Он преобразует тепловую энергию в электрический сигнал, что позволяет использовать его в различных системах контроля и безопасности.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '95fba4da-01df-4ae8-b91b-353946bdd155',
    'Электронный барьер',
    'CONCEPT',
    '{"properties": ["электрический импульс", "датчики движения", "автоматический режим работы", "возможность настройки уровня срабатывания"]}'::jsonb,
    'Электронный барьер — это система защиты, которая использует электрические импульсы для предотвращения несанкционированного доступа. Она активизируется при попытке проникновения и может срабатывать как физически, так и виртуально.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '521231e1-149e-40be-b16a-c8ff5d2c0af2',
    'Транзистор',
    'CONCEPT',
    '{"properties": ["биполярная/полевая транзисторная структура", "Способность к усилению", "Характеристики переключения", "напряжением регулирование"]}'::jsonb,
    'Транзистор — это半导体器件，用于放大或开关电子信号和电能。它由一个基区、发射极和集电极组成，能够控制电流的流动。',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '49ccff1e-86c3-4753-a9cc-93fc7adfa76b',
    'колебательный контур',
    'CONCEPT',
    '{"properties": ["индуктивность", "емкость", "резонансная частота", "пограничное сопротивление", "эффективность колебаний"]}'::jsonb,
    'Колебательный контур представляет собой электрическую схему, состоящую из индуктивности и емкости, которые взаимодействуют для генерации колебаний. Этот контур может быть использован в различных приложениях, таких как трансформаторы, резонансные приемники и генераторы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7a19393a-459f-4be7-9078-b1d0ffd094da',
    'цепь',
    'CONCEPT',
    '{"properties": ["сцепление", "максимальная нагрузка", "пластичность", "длина"]}'::jsonb,
    'Цепь представляет собой последовательность звеньев, соединенных между собой для передачи силы или информации. Она используется в различных инженерных системах и механических устройствах для обеспечения плавного передвижения нагрузок.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'faf0f627-db1d-4cca-8053-115243e70ae3',
    'Электродвигатель',
    'CONCEPT',
    '{"properties": ["Типы электродвигателей", "Номинальная мощность", "эффективность", "обороты в минуту"]}'::jsonb,
    'Электродвигатель — это устройство, преобразующее электрическую энергию в механическую работу. Он состоит из статора и ротора, которые взаимодействуют для создания вращения.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd68b4912-e3a5-4bb2-a2c6-5916e09365dc',
    'эллиптическая тренировочная платформа',
    'CONCEPT',
    '{"properties": ["эллиптическая траектория движения", "минимальное ударное воздействие на суставы", "комбинированный вид тренировки (бег и велосипед)", "высокий уровень комфорта", "регулируемая интенсивность нагрузки"]}'::jsonb,
    'Эллиптическая тренировочная платформа представляет собой высокотехнологичное оборудование для физической подготовки, обеспечивающее непрерывное движение в эллиптической траектории. Она сочетает элементы бега и велосипеда, что позволяет тренировать разнообразные группы мышц с минимальным ударным воздействием на суставы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '36d058d2-b35e-4941-9d09-a0776d01b36b',
    'электрический ток',
    'CONCEPT',
    '{"properties": ["движение заряженных частиц", "проводник", "амплитуда тока", "частота колебаний", "напряжение"]}'::jsonb,
    'Электрический ток представляет собой движение заряженных частиц (обычно электронов) по проводнику. Этот процесс является основой для передачи энергии и информации в различных устройствах и системах.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd1a5d460-a81b-4013-9069-88e417ec0e3a',
    'ткать',
    'CONCEPT',
    '{"properties": ["Физическая связность", "модульная", "Возможности интеграции", "адаптивность"]}'::jsonb,
    'Концептуальный узел «ткать» представляет собой процесс или механизм, который позволяет соединять и объединять различные компоненты или системы для создания более сложной структуры. Этот процесс может быть физическим (например, ткань из нитей) или метафорическим (например, программное обеспечение из модулей).',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '7678fb14-f9e1-4efb-8b4f-c707c24f1817',
    'сигнал',
    'CONCEPT',
    '{"properties": ["тип", "направление", "сила", "Частота", "Метод кодирования"]}'::jsonb,
    'Сигнал представляет собой физическое или электрическое воздействие, которое используется для передачи информации в системах управления и коммуникациях. Он может быть аналоговым или цифровым, зависит от требований к точности и скорости передачи данных.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '49b130d6-bae1-4b35-add3-ac50d889f3c5',
    'Ионизирующая плазма',
    'CONCEPT',
    '{"properties": ["высокая температура", "высокое содержание ионов и электронов", "электрическое и магнитное поле", "высокая энергия частиц", "применение в различных отраслях"]}'::jsonb,
    'Ионизирующая плазма представляет собой газ, который был ионизирован до состояния с высоким содержанием положительно заряженных атомарных ядер (ионов) и отрицательно заряженных электронов. Она образуется при нагревании или воздействии внешних электрических полей на газ, что приводит к разделению электронов от атомов и созданию активного состояния плазмы.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    'd46bece8-aa5c-42f6-a436-f6965c7b60e1',
    'усиление звука',
    'CONCEPT',
    '{"properties": ["Амплитудное усиление", "Частотная характеристика", "Эффективность преобразования энергии", "Шумоподавление", "Соответствие стандартам качества"]}'::jsonb,
    'Усиление звука — это процесс увеличения амплитуды электрического сигнала, передающего акустические волны. Это достигается с помощью специализированного оборудования и программного обеспечения для улучшения качества воспроизведения или записи звука.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);


INSERT INTO agi_evolution.knowledge_nodes (id, name, node_type, properties, description, embedding, parameters, metadata, created_at, updated_at, theme_id)
VALUES (
    '200c4169-46cf-4d7a-9be2-bbf9df64e482',
    'многомодульный демодулятор',
    'CONCEPT',
    '{"properties": ["поддержка различных модуляционных схем", "высокая точность разъединения сигнала", "многомодульная структура", "простота настройки и использования", "широкий диапазон частот работы"]}'::jsonb,
    'Многомодульный демодулятор предназначен для разъединения комплексного сигнала на его реальную и мнимую составляющие, обеспечивая поддержку нескольких модуляционных схем в одном устройстве. Это позволяет системе эффективно работать с различными типами сигналов без необходимости использования отдельного демодулятора для каждого типа.',
    NULL,
    '{}'::jsonb,
    '{}'::jsonb,
    NOW(),
    NOW(),
    NULL
);

COMMIT;
