// ============================================================
//  КОНФИГ ИГРЫ — все числа, формулы и параметры мини-игр здесь.
//  Чтобы добавить предмет: описать его тут (items), добавить
//  модель в sprites.js и (если нужно) окно действий в sheets.js.
// ============================================================

const pow = Math.pow;

export const CONFIG = {
  saveKey: 'steelrock.v1',
  autosaveMs: 5000,
  tickMs: 250,
  maxOfflineSec: 7 * 24 * 3600,   // сколько реального времени засчитывать при возврате
  offlineReportMinSec: 45,        // показывать отчёт «пока вас не было» от этого порога

  room: { size: 8, tileW: 96, tileH: 48, wallH: 220 },

  // Стартовое состояние
  start: {
    balance: 120,
    buffer: 0,
    satiety: 70,
    attempts: 2,
    levels: { miner: 1, bed: 1, kitchen: 1, pc: 1 },
  },

  // Фермы в слотах: каждая добавляет долю к доходу и вместимости буфера
  slots: { boost: 0.5, base: 150, growth: 1.6 },

  // Попытки для игр на ПК
  attempts: {
    baseCooldownMin: 60,   // 1 попытка в 60 минут (до влияния кровати)
    baseMax: 3,            // базовый запас
    starvedSpeedMult: 0.55 // при сытости 0 восстановление медленнее на 45%
  },

  // ----------------------------------------------------------
  //  ПРЕДМЕТЫ
  // ----------------------------------------------------------
  items: {
    miner: {
      name: 'Ферма', icon: '',
      desc: 'Видеокарты на ящиках генерируют монеты в буфер. Не забывай забирать!',
      maxLevel: 10,
      size: { w: 2, d: 2 }, height: 62,
      defaultPos: { x: 3, y: 5, rot: 0 },
      upgrade: { base: 80, growth: 1.6 },
      incomePerHour: l => 10 * pow(1.45, l - 1),       // монет/час в буфер
      bufferCap:     l => Math.round(40 * pow(1.5, l - 1)), // вместимость буфера
    },
    bed: {
      name: 'Кровать', icon: '',
      desc: 'Отдых сокращает время восстановления попыток и увеличивает их запас.',
      maxLevel: 10,
      size: { w: 3, d: 2 }, height: 44,
      defaultPos: { x: 4, y: 0, rot: 0 },
      upgrade: { base: 100, growth: 1.7 },
      cooldownMult:  l => pow(0.9, l - 1),               // множитель базового отката
      extraAttempts: l => Math.floor((l - 1) / 3),       // +1 к запасу каждые 3 уровня
    },
    kitchen: {
      name: 'Запасы еды', icon: '',
      desc: 'Еда держит персонажа сытым. Голодный — медленнее восстанавливает попытки.',
      maxLevel: 10,
      size: { w: 2, d: 2 }, height: 104,
      defaultPos: { x: 0, y: 5, rot: 0 },
      upgrade: { base: 90, growth: 1.65 },
      satietyHours: l => 4 + (l - 1) * 1.0,              // часов от 100% до 0%
      feedCost:     l => Math.round(20 * pow(1.25, l - 1)),
      feedRestore:  l => Math.min(100, 45 + 5 * (l - 1)),  // +% сытости за кормление
      feedBonus:    l => 0.05 * l,                         // бонус: доля прогресса попытки
      quality: ['Лапша быстрого приготовления', 'Бутерброды', 'Домашний обед', 'Фермерский набор', 'Меню от шефа'],
      qualityName(l) { return this.quality[Math.min(this.quality.length - 1, Math.floor((l - 1) / 2))]; },
    },
    pc: {
      name: 'Компьютер', icon: '',
      desc: 'Мини-игры за попытки. Прокачка повышает награду.',
      maxLevel: 10,
      size: { w: 3, d: 2 }, height: 96,
      defaultPos: { x: 0, y: 0, rot: 0 },
      upgrade: { base: 120, growth: 1.8 },
      rewardMult: l => 1 + 0.1 * (l - 1),
    },
  },

  // ----------------------------------------------------------
  //  МИНИ-ИГРЫ
  // ----------------------------------------------------------
  minigames: {
    packet: {
      title: 'Перехват пакета', icon: '', duration: 25,
      summary: 'Лови тапом летящие пакеты PKT — это очки и комбо. Спам (SPAM) не трогай, ловушки (TRAP) сбивают комбо и снимают очки.',
      rewardInfo: 'Награда: итоговый счёт × точность попаданий; бонус за раунд без ловушек.',
      params: {
        nodeSize: 58,
        weights: { packet: 0.58, noise: 0.27, trap: 0.15 },
        speedMin: 140, speedMax: 230,
        spawnMax: 0.8, spawnMin: 0.42,       // интервал спавна (сек): в начале → в конце
        packetPts: 10, comboStep: 2, comboCap: 10,
        noisePenalty: 2, trapPenalty: 25,
        perScore: 0.12, accBase: 0.5, cleanBonus: 1.25,
      },
    },
    port: {
      title: 'Взлом порта', icon: '', duration: 30,
      summary: 'Поворачивай сегменты кабеля тапом (на 90°) и соедини ВХОД с ВЫХОДОМ. Тёмные узлы — стены.',
      rewardInfo: 'Награда: за замкнутую цепь + бонус за остаток времени и малое число поворотов; без цепи — доля за прогресс.',
      params: {
        grid: 5, wallChance: 0.4, minPath: 7,
        baseWin: 25, perSecLeft: 0.8, effBonus: 15, partialMax: 15,
      },
    },
    pulse: {
      title: 'Ловля импульса', icon: '', duration: 25,
      summary: 'Следи за графиком: спокойно → импульс → резкий откат. Жми «Войти» в начале импульса и «Зафиксировать» до отката.',
      rewardInfo: 'Награда: прибыль сделок и чистота входа/выхода. Не успел до отката — позицию выбьет с убытком.',
      params: {
        tickMs: 60, windowSec: 7,
        calm: [2.2, 3.6], impulse: [1.8, 2.6], crash: [0.9, 1.4],
        calmVol: 0.0035, revert: 0.012,
        impulseStep: [0.004, 0.008], crashStep: [0.010, 0.018],
        pointsPerPct: 10, perPoint: 0.06, cleanCatch: 0.55, cleanBonus: 8, minReward: 5,
      },
    },
    bugs: {
      title: 'Охота за багами', icon: '', duration: 25,
      summary: 'В логах системы спрятаны 3–4 аномалии (битый статус, температура, CRC, нагрузка…). Найди и нажми их все.',
      rewardInfo: 'Награда: за найденные баги + скорость. Клик по нормальной строке — штраф к времени и монетам.',
      params: {
        lines: 10, bugsMin: 3, bugsMax: 4,
        bugPts: 100, missPts: 20,
        perBug: 14, perSecLeft: 1.0, missCoins: 3, missPenaltySec: 1.5,
      },
    },
  },
};
