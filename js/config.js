// Конфиг игры: числа, цены ферм и параметры мини-игр.

export const CONFIG = {
  saveKey: 'steelrock.v1',
  autosaveMs: 5000,
  tickMs: 250,
  maxOfflineSec: 7 * 24 * 3600,   // сколько реального времени засчитывать при возврате
  offlineReportMinSec: 45,        // показывать отчёт «пока вас не было» от этого порога

  // Стартовое состояние
  start: { balance: 120, buffer: 0 },

  // Доход: первая ферма стоит сразу, каждая новая в слоте прибавляет долю к доходу и вместимости буфера
  income: { perHour: 10, buffer: 40 },
  slots: { boost: 0.5, base: 150, growth: 1.6 },

  // Магазин. Цены в звёздах лежат в art/rooms/layouts.json (stars). Пока free: true, всё ставится бесплатно:
  // оплату включать только после переноса покупок на сервер.
  shop: { free: true },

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
