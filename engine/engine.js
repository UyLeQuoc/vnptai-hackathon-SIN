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
    secrecy: ['isolation', 'strong', 'Bị dặn phải giữ bí mật'],
    kept_apart: ['isolation', 'strong', 'Bị bắt ở một mình hoặc không được tắt máy'],
    guaranteed_return: ['hook', 'strong', 'Được hứa lãi cao, chắc chắn'],
    never_met: ['hook', 'strong', 'Chưa từng gặp người nhận ngoài đời'],
    unverified_relative: ['hook', 'strong', 'Người thân nhờ chuyển tiền qua tin nhắn, chưa gọi lại để xác nhận'],
    authority_named: ['hook', 'weak', 'Có nhắc tới cơ quan chức năng'],
    urgency: ['pressure', 'weak', 'Bị hối thúc chuyển gấp'],
    on_call: ['isolation', 'weak', 'Đang nghe điện thoại trong lúc chuyển tiền'],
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

  // Spoken forms are mapped before accents are removed: "hổng" (not) and "hỏng" (broken) look the same after.
  const SPOKEN = [[/(^|\s)(hổng|hông|hok|hem|hong|chả|chẳng|chớ|đâu)(?=\s)/g, '$1không'], [/(^|\s)(kêu|biểu|bẩu)(?=\s)/g, '$1bảo'],
    [/(^|\s)(dút|zút)(?=\s)/g, '$1rút'], [/(^|\s)(dzậy|zậy|dậy|thế)(?=\s|$)/g, '$1vậy'], [/phây\s?búc|phây|\bfb\b/g, 'facebook']];
  // "gấp" (urgent) and "gặp" (meet) also collide without accents, so urgency gets its own word first.
  const markUrgent = (t) => (/[^\x00-\x7f]/.test(t) ? t.replace(/gấp(?! (đôi|ba|bốn|năm|mười|nhiều|\d))/g, 'khẩn')
    : t.replace(/(chua( \S+){0,2} )?\bgap\b(?! (doi|ba|muoi|nhieu|mat|ngoai|\d))/g, (m, notYet) => (notYet ? m : 'khan')));
  const plain = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/\s+/g, ' ').trim();
  const norm = (s) => plain(SPOKEN.reduce((t, [from, to]) => t.replace(from, to), markUrgent(String(s || '').toLowerCase().normalize('NFC'))));

  const AUTHORITY = /\b(cong an|canh sat|vien kiem sat|kiem sat vien|toa an|co quan (dieu tra|chuc nang)|bo cong an|thanh tra|lenh bat|hai quan|cuc thue|bao hiem xa hoi)\b/;
  const CHECK = /(xac minh|dieu tra|chung minh (minh )?(trong sach|vo toi)|chung minh tai san|phi dieu tra|bao lanh|tai khoan (an toan|tam giu)|rua tien|kiem tra (dong|nguon) tien)/;
  const MONEY = /\b(chuyen|nop|gui|dong|rut)\b/;
  const BANK = /\b(ngan hang|nhan vien|giao dich vien|app|ung dung|ngoai quay)\b/;
  const FAMILY = /\b(con|chau|chi|anh|em|bo|me|ba|ma|bac|chu|co|di|sep|ban|be)\b/;
  const REMOTE = /\b(nhan tin|tin nhan|goi video|ghi am|nhan zalo|nhan qua|zalo|messenger|facebook|so la)\b/;
  const UNSURE = /(khong (thay )?(nghe|bat) may|thue bao|goi (lai )?(so (cu|thuong)|khong duoc)|tat ngom|so la|(muon|vao|vo) (so )?tai khoan (cua )?(ban|nguoi|ong|ba|anh|chi|sep|dong nghiep)|tai khoan (nguoi la|la)|(hong|mat|roi)( \S+){0,2} (may|dien thoai)|(dien thoai|may)( \S+){0,2} (hong|mat|roi|hu))/;
  const TEXT_RULES = [
    ['told_what_to_say', (t) => /\b(dan|bay|huong dan)( (?!dung|cam)\S+){0,8} (noi|khai|tra loi|ghi)\b(?! (voi|cho) ai)/.test(t) && !/\b(dan|bay)( \S+){0,4} (dung|cam|khong duoc|khong) (noi|ke)/.test(t)
      || /\b(bao|yeu cau)( \S+){0,5} (cu |phai )(noi|khai|tra loi|ghi)\b/.test(t)
      || (BANK.test(t) && /\bhoi( \S+){0,4} (cu |phai |la )?(noi|khai|tra loi|bao)\b/.test(t) && /\b(dan|bao|cu|yeu cau|phai)\b/.test(t))],
    ['authority_check', (t) => AUTHORITY.test(t) && CHECK.test(t) && MONEY.test(t)
      || /(chuyen|gui)( \S+){0,8} tai khoan (an toan|tam giu|trung gian( \S+){0,2} xac minh)/.test(t)],
    ['authority_named', (t) => AUTHORITY.test(t)],
    ['pay_to_withdraw', (t) => /\b(nop|dong|nap|chuyen)\b( \S+){0,14} (moi|de|thi|roi)\b( \S+){0,7} (rut|nhan lai|hoan (tien|lai|tra)|mo khoa|mo lenh|giai ngan|tra lai|nhan duoc (qua|tien|thuong))/.test(t)
      || /\bphi( \S+){0,3} (giai phong|thong quan|mo khoa|bao dam)\b/.test(t)],
    ['secrecy', (t) => /\b(giu bi mat|giu kin|dung|cam|khong duoc|khong cho|khong nen)( co)?( (noi|ke|tiet lo|cho|de|he))+( \S+){0,4} \b(ai|voi|biet|chong|vo|con|gia dinh|nguoi nha)\b/.test(t) || /\b(giu bi mat|giu kin|tuyet doi bi mat)\b/.test(t)],
    ['kept_apart', (t) => /((khong duoc|dung|cam) (tat|cup|ngat|roi) (may|dien thoai|cuoc goi)|\bo (yen )?(mot minh|trong phong|trong nha nghi)|thue( \S+){0,2} (phong|khach san|nha nghi)|giu (may|cuoc goi)|(mo|bat|vao) zoom)/.test(t)],
    ['guaranteed_return', (t) => /(cam ket( \S+){0,2} (lai|loi|loi nhuan)|\b(lai|loi)( \S+){0,4} (moi|mot|tren|\/) ?(ngay|tuan|thang)|bao (lai|loi)|chac (chan )?(an|lai|loi|co loi)|khong bao gio lo|khong( \S+)? rui ro|loi gap|x[2-9] tai khoan)/.test(t)],
    ['never_met', (t) => (/\bchua( \S+){0,2} gap\b/.test(t) && !/\b(truong|cong ty|xuong|benh vien)\b/.test(t)) || /\bquen( \S+){0,4} (qua|tren) (mang|facebook|zalo|tinder|app)\b/.test(t)],
    ['unverified_relative', (t) => FAMILY.test(t) && REMOTE.test(t) && MONEY.test(t) && UNSURE.test(t)
      || /(nhan tin|zalo|facebook|messenger)( \S+){0,10} (muon tien|vay tien|nho chuyen|chuyen giup|chuyen khan)/.test(t)],
    ['urgency', (t) => /\b(khan|ngay lap tuc|ngay bay gio|lien bay gio|trong (vong )?\d+ (phut|gio|tieng)|khong thi bi|keo bi|het han)\b/.test(t)],
  ];

  // "Không có công an nào gọi" and "tôi biết trò giả công an rồi" must not count. Only that clause is dropped.
  const DENIAL = /(\bkhong (co |he )?(ai|cong an|chuyen|viec|nguoi nao)( \S+){0,5} (dan|bao|goi|yeu cau|ep|xui|hua|bat|noi doi)|\bkhong phai\b|\bchua ai\b|\b(biet|nghe|xem|doc|canh giac)( \S+){0,5} (lua dao|tro gia|canh bao|chieu))/;
  const clauses = (text) => String(text || '').split(/[.!?;\n]+|,\s*(?=nhưng|mà|còn|đây)/i).map(norm).filter(Boolean);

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
    // "Nam" matches NGUYEN VAN NAM; "Nguyễn Văn Nam" does not match TRAN MINH NAM.
    // Names skip the spoken-word mapping, or HONG (Hồng) would become "không".
    const [a, b] = [claimedName, payeeName].map((name) => plain(name.toLowerCase()).split(' '));
    return a[a.length - 1] !== b[b.length - 1] || a.some((word) => !b.includes(word));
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
