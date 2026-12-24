// Second Thought decision engine: fixed rules, no AI, no network, no dependencies.
// Works as a classic <script> (window.SecondThought) and as a CommonJS module.
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.SecondThought = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const HOLD_LIMIT = 400_000_000; // default limit in State Bank document 6190/NHNN-TT
  const RESULTS = ['keep_waiting', 'offer_extend', 'handover']; // ordered; there is no "safe"

  // act: hook | pressure | isolation | cover | route
  const SIGNALS = {
    payee_flagged: ['route', 'hard', 'Tài khoản nhận nằm trong danh sách nghi ngờ của ngân hàng'],
    remote_control: ['route', 'hard', 'Điện thoại đang bị điều khiển từ xa'],
    told_what_to_say: ['cover', 'hard', 'Có người dặn khách phải trả lời ngân hàng thế nào'],
    authority_check: ['hook', 'hard', 'Người xưng là cơ quan chức năng đòi chuyển tiền để xác minh, điều tra'],
    pay_to_withdraw: ['hook', 'hard', 'Bị đòi nộp thêm tiền mới được rút tiền'],
    payee_mismatch: ['cover', 'strong', 'Người nhận không khớp với lời khách kể'],
    wait_removed: ['route', 'strong', 'Vừa tắt thời gian chờ hoặc nâng hạn mức'],
    split_transfers: ['route', 'strong', 'Chia nhỏ tiền cho người nhận mới, tổng vượt hạn mức'],
    secrecy: ['isolation', 'strong', 'Được yêu cầu giữ bí mật'],
    kept_apart: ['isolation', 'strong', 'Bị yêu cầu ở một mình hoặc không được tắt máy'],
    guaranteed_return: ['hook', 'strong', 'Được hứa lãi cao, chắc chắn'],
    never_met: ['hook', 'strong', 'Chưa từng gặp người nhận ngoài đời'],
    unverified_relative: ['hook', 'strong', 'Người thân nhờ chuyển tiền qua tin nhắn, chưa gọi lại để xác nhận'],
    authority_named: ['hook', 'weak', 'Có nhắc tới cơ quan chức năng'],
    urgency: ['pressure', 'weak', 'Bị hối thúc chuyển gấp'],
    on_call: ['isolation', 'weak', 'Đang có cuộc gọi trong lúc giao dịch'],
    savings_closed: ['route', 'weak', 'Vừa tất toán sổ tiết kiệm trước hạn'],
    no_answer: ['cover', 'weak', 'Khách chưa muốn trả lời'],
  };

  // What the scammer tends to say next. Shown to the customer before the scammer says it.
  const SCRIPTS = [
    { id: 'fake_authority', name: 'Giả danh công an, viện kiểm sát, tòa án',
      signals: ['authority_check', 'authority_named', 'secrecy', 'kept_apart'],
      nextLine: 'Ngân hàng có hỏi thì cứ nói chuyển cho con làm nhà. Không được kể với ai.',
      truth: 'Công an không yêu cầu người dân chuyển tiền để xác minh hay điều tra qua điện thoại.' },
    { id: 'investment', name: 'Đầu tư lãi cao',
      signals: ['guaranteed_return', 'pay_to_withdraw'],
      nextLine: 'Muốn rút tiền thì phải nộp thêm phí hoặc thuế trước.',
      truth: 'Bị đòi nộp thêm tiền mới cho rút là dấu hiệu lừa đảo.' },
    { id: 'relative', name: 'Giả người thân, bạn bè, sếp',
      signals: ['unverified_relative', 'urgency'],
      nextLine: 'Điện thoại đang hỏng, đừng gọi, chuyển giúp ngay nhé.',
      truth: 'Hãy gọi lại vào số quen thuộc đã lưu từ trước.' },
    { id: 'romance', name: 'Người quen qua mạng',
      signals: ['never_met'],
      nextLine: 'Quà bị giữ ở hải quan, em đóng phí giúp anh.',
      truth: 'Chưa gặp ngoài đời thì chưa biết họ là ai.' },
    { id: 'cover_story', name: 'Lời dặn khi ngân hàng hỏi',
      signals: ['told_what_to_say', 'payee_mismatch', 'wait_removed', 'split_transfers'],
      nextLine: 'Ngân hàng hỏi thì nói chuyển cho người nhà, rồi tắt thời gian chờ đi.',
      truth: 'Người làm ăn đàng hoàng không dặn bạn nói dối ngân hàng.' },
  ];

  const norm = (s) => String(s || '').toLowerCase().normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/\s+/g, ' ').trim();

  const AUTHORITY = /\b(cong an|canh sat|vien kiem sat|kiem sat vien|toa an|co quan dieu tra|bo cong an|thanh tra|lenh bat)\b/;
  const CHECK = /(xac minh|dieu tra|chung minh (minh )?(trong sach|vo toi)|tai khoan (an toan|tam giu)|tam giu|rua tien|kiem tra (dong|nguon) tien)/;
  const MONEY = /\b(chuyen|nop|gui|dong|rut)\b/;
  const TEXT_RULES = [
    ['told_what_to_say', (t) => /(dan|bao|bay|huong dan|yeu cau)( \S+){0,8} (noi|tra loi|khai)( \S+){0,6} (ngan hang|nhan vien|giao dich vien)/.test(t)
      || /(ngan hang|nhan vien|giao dich vien)( \S+){0,3} hoi( \S+){0,6} (noi|tra loi|khai|bao)/.test(t)],
    ['authority_check', (t) => AUTHORITY.test(t) && CHECK.test(t) && MONEY.test(t)],
    ['authority_named', (t) => AUTHORITY.test(t)],
    ['pay_to_withdraw', (t) => /(nop|dong|nap|chuyen)( \S+){0,8} (moi|de)( \S+){0,3} (rut|nhan lai|giai ngan)/.test(t)],
    ['secrecy', (t) => /(giu bi mat|khong duoc (noi|ke|tiet lo)|dung (noi|ke) (voi|cho) ai|cam (noi|tiet lo))/.test(t)],
    ['kept_apart', (t) => /(khong duoc (tat may|cup may|ngat may)|o mot minh|thue (phong|khach san|nha nghi)|giu may|o trong phong)/.test(t)],
    ['guaranteed_return', (t) => /(cam ket (lai|loi nhuan)|lai( \S+){0,3} (moi|mot|\/) ?(ngay|tuan|thang)|bao lai|chac chan (lai|co loi)|khong (co )?rui ro|x[2-9] tai khoan)/.test(t)],
    ['never_met', (t) => /(chua (tung )?gap|chua gap mat|quen (qua|tren) mang)/.test(t)],
    ['unverified_relative', (t) => /(nhan tin|zalo|facebook|messenger)( \S+){0,10} (muon|vay|nho chuyen|chuyen giup|chuyen gap)/.test(t)],
    ['urgency', (t) => /(gap|ngay lap tuc|trong (vong )?\d+ (phut|gio|tieng)|khong thi bi|het han)/.test(t)],
  ];

  // "Không có công an nào gọi" must not count. Only the clause that holds the denial is dropped.
  const DENIAL = /\b(khong (co )?(ai|he|phai|cong an)|chang co ai|chua ai|khong co (chuyen|viec))\b/;
  const clauses = (text) => String(text || '').split(/[.!?;\n]+|,\s*(?=nhưng|mà|còn)/i).map(norm).filter(Boolean);

  function readText(text) {
    const kept = clauses(text).filter((c) => !DENIAL.test(c)).join(' . ');
    return TEXT_RULES.filter(([, test]) => test(kept)).map(([id]) => id);
  }

  function readFacts(f) {
    const out = [];
    if (f.payeeFlagged) out.push('payee_flagged');
    if (f.remoteControl) out.push('remote_control');
    if (f.waitChange === 'off' || f.waitChange === 'raised') out.push('wait_removed');
    const others = f.otherNewPayeeTotal24h || 0;
    if (others > 0 && f.amount < HOLD_LIMIT && f.amount + others >= HOLD_LIMIT) out.push('split_transfers');
    if (f.onCall) out.push('on_call');
    if (f.savingsClosedEarly) out.push('savings_closed');
    return out;
  }

  // The story itself is never a signal; only a mismatch with the payee name the bank holds.
  function payeeMismatch(claimedName, payeeName) {
    if (!claimedName || !payeeName) return false;
    const a = norm(claimedName).split(' '), b = norm(payeeName).split(' ');
    return a[a.length - 1] !== b[b.length - 1];
  }

  // Kept alone by someone claiming to be an authority: the person may be in danger, not only the money.
  const isUrgent = (ids) => ids.includes('kept_apart')
    && (ids.includes('authority_check') || ids.includes('authority_named'));

  function decide(ids) {
    const level = (l) => ids.filter((id) => SIGNALS[id][1] === l);
    const strong = level('strong');
    if (level('hard').length || isUrgent(ids)) return 'handover';
    if (new Set(strong.map((id) => SIGNALS[id][0])).size >= 2) return 'handover';
    if (strong.length || level('weak').length >= 3) return 'offer_extend';
    return 'keep_waiting';
  }

  function shouldStart(f) {
    return Boolean(f.payeeFlagged || (f.newPayee && f.amount >= HOLD_LIMIT)
      || readFacts(f).some((id) => id === 'split_transfers' || id === 'wait_removed'));
  }

  function openCase(facts) {
    return apply({ facts, signals: [], result: 'keep_waiting', urgent: false, input: 'voice', log: [] }, { type: 'facts', facts });
  }

  // Events: facts | text (speech) | document (OCR text) | tap | payee_name | silence | ai_failed
  function apply(state, event) {
    let found = [];
    let input = state.input;
    let facts = state.facts;
    if (event.type === 'facts') { facts = { ...facts, ...event.facts }; found = readFacts(facts); }
    else if (event.type === 'text' || event.type === 'document') found = readText(event.text);
    else if (event.type === 'tap') found = SIGNALS[event.signal] ? [event.signal] : [];
    else if (event.type === 'payee_name') found = payeeMismatch(event.name, facts.payeeName) ? ['payee_mismatch'] : [];
    else if (event.type === 'silence') found = ['no_answer'];
    else if (event.type === 'ai_failed') input = 'tap';
    else throw new Error(`Unknown event: ${event.type}`);

    const known = new Set(state.signals.map((s) => s.id));
    const added = [...new Set(found)].filter((id) => !known.has(id)).map((id) => ({
      id, act: SIGNALS[id][0], level: SIGNALS[id][1], label: SIGNALS[id][2],
      source: event.type, quote: event.text || event.name || null,
    }));
    const signals = [...state.signals, ...added];
    const ids = signals.map((s) => s.id);
    const next = decide(ids);
    const result = RESULTS[Math.max(RESULTS.indexOf(state.result), RESULTS.indexOf(next))];
    const urgent = state.urgent || isUrgent(ids);
    return { facts, signals, result, urgent, input, log: [...state.log, { event: event.type, added: added.map((s) => s.id), result }] };
  }

  function scriptCard(state) {
    const ids = new Set(state.signals.map((s) => s.id));
    const scored = SCRIPTS.map((s) => ({ s, n: s.signals.filter((id) => ids.has(id)).length }));
    const best = scored.reduce((a, b) => (b.n > a.n ? b : a));
    return best.n ? best.s : SCRIPTS.find((s) => s.id === 'cover_story');
  }

  function whenWaitEnds(state) {
    return state.result === 'handover' ? 'bank_policy_case_open' : 'normal_bank_rules';
  }

  return { HOLD_LIMIT, RESULTS, SIGNALS, SCRIPTS, readText, shouldStart, openCase, apply, scriptCard, whenWaitEnds };
});
