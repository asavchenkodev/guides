// Numbers quoted in Section 5.7 (Figure 5.6). Run: node book/tools/write/deep-learning-vision/experiments/check_interactive.js
const M = require('../interactive.js');
const f = b => b.toFixed(2);
console.log('IoU A-B (GT)', f(M.iou(M.GT[0].box, M.GT[1].box)), ' a1-b1', f(M.iou(M.CAND[0].box, M.CAND[3].box)),
  ' a1-a2', f(M.iou(M.CAND[0].box, M.CAND[1].box)), ' a1-a3', f(M.iou(M.CAND[0].box, M.CAND[2].box)),
  ' b1-b2', f(M.iou(M.CAND[3].box, M.CAND[4].box)), ' a1-b2', f(M.iou(M.CAND[0].box, M.CAND[4].box)));
for (const [m, nt, s] of [['greedy', 0.5, 0], ['greedy', 0.45, 0], ['greedy', 0.6, 0], ['greedy', 0.7, 0], ['greedy', 0.8, 0], ['linear', 0.3, 0], ['linear', 0.5, 0], ['gauss', 0, 0.3], ['gauss', 0, 0.5], ['gauss', 0, 0.8], ['gauss', 0, 1.2], ['gauss', 0, 1.5], ['linear', 0.7, 0]]) {
  const r = M.nms(M.CAND, m, nt, s), e = M.evaluate(r, 0.4);
  console.log(`${m} nt=${nt} sigma=${s}: TP ${e.tp} FP ${e.fp} missed ${e.missed} | ` + r.map(c => `${c.id}:${f(c.f)}`).join(' '));
}
