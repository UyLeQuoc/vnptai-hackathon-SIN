// Interface pieces shared by the prototype and the film. Each function takes plain values and returns markup.
(function () {
  'use strict';
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const vnd = (n) => Number(n || 0).toLocaleString('vi-VN');
  const PATHS = {
    back: '<path d="M15 5l-7 7 7 7"/>', phone: '<path d="M6.5 3.5h3l1.6 4.2-2 1.5a12 12 0 0 0 5.7 5.7l1.5-2 4.2 1.6v3a2 2 0 0 1-2.2 2A17 17 0 0 1 4.5 5.7a2 2 0 0 1 2-2.2z"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>', send: '<path d="M12 19V5M6 11l6-6 6 6"/>', check: '<path d="M5 12.5l4.6 4.5L19 7.5"/>', x: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    paper: '<path d="M7 3.5h7l4 4v13H7zM14 3.5v4h4M10 12h5M10 16h5"/>', clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>', person: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c1-4 4-5.5 7.5-5.5s6.5 1.5 7.5 5.5"/>', split: '<path d="M4 12h6l4-5h6M10 12l4 5h6M17 4l3 3-3 3M17 14l3 3-3 3"/>', next: '<path d="M5 12h14M13 6l6 6-6 6"/>', arrow: '<path d="M9 5l7 7-7 7"/>',
  };
  const icon = (n, c = '') => `<svg class="i ${c}" viewBox="0 0 24 24" aria-hidden="true">${PATHS[n]}</svg>`;
  const logo = (bg = 'var(--amber)', fg = 'var(--ink)') => `<svg class="mark" viewBox="0 0 48 48" aria-hidden="true"><path d="M24 3c12 0 21 8.3 21 19s-9 19-21 19c-2.3 0-4.5-.3-6.5-.9L7 45l2.3-9.5C5.4 32 3 27.3 3 22 3 11.3 12 3 24 3z" fill="${bg}"/><rect x="16.5" y="13" width="5.5" height="18" rx="2.2" fill="${fg}"/><rect x="26" y="13" width="5.5" height="18" rx="2.2" fill="${fg}"/></svg>`;
  const initials = (n) => { const w = n.trim().split(/\s+/); return (w.length > 1 ? w[w.length - 2][0] : '') + w[w.length - 1][0]; };
  const hours = (left) => `<div class="hours" data-k="hours">${Array.from({ length: 24 }, (_, i) => { const gone = 24 - left; return i + 1 <= gone ? '<i></i>' : i < gone ? `<i class="now" style="--p:${((gone - i) * 100).toFixed(0)}%"></i>` : '<i class="on"></i>'; }).join('')}</div>`;

  const phone = (body, o = {}) => `<div class="ph ${o.cls || ''}" ${o.attr || ''}>
    <div class="ph-status"><span class="num">${o.time || '21:14'}</span><span><svg width="18" height="12" viewBox="0 0 18 12" fill="currentColor"><rect y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/><rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" width="3" height="12" rx="1"/></svg><svg width="27" height="13" viewBox="0 0 27 13"><rect x=".5" y=".5" width="23" height="12" rx="3.5" fill="none" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="16" height="9" rx="2" fill="currentColor"/><rect x="25" y="4" width="1.5" height="5" rx=".75" fill="currentColor" opacity=".45"/></svg></span></div>
    <div class="ph-isle ${o.call ? 'on' : ''}" data-k="isle">${icon('phone')}<span class="num" data-k="calltime">${o.call || ''}</span></div>${body}<i class="ph-home"></i></div>`;
  const nav = (title) => `<div class="ph-nav">${icon('back')}<b>${title}</b></div>`;
  const navST = () => `<div class="ph-nav">${icon('back')}<div class="who"><span style="font-size:38px">${logo()}</span><span><b>Second Thought</b><small>Trợ lý AI của HoaTam Bank</small></span></div></div>`;
  const said = (who, html, k = '') => `<div class="said ${who}" ${k ? `data-k="${k}"` : ''}>${html}</div>`;
  const chips = (list) => `<div class="chips" data-k="chips">${list.map((c) => `<button class="chip" ${c.attr || ''}>${c.text || c}</button>`).join('')}</div>`;

  // The scammer's call: ringing, then talking, then ended.
  const ring = (o = {}) => phone(`<div class="ph-body"><div class="caller"><span class="ava">${icon('person')}</span><h2>Số lạ</h2><p>Cuộc gọi đến</p></div><div style="flex:1"></div><div class="two"><button class="btn no" data-act="hang">Từ chối</button><button class="btn yes" data-act="next">${icon('phone')}Nghe máy</button></div></div>`, { cls: 'dark', ...o });
  const call = (lines, o = {}) => phone(`<div class="ph-body"><div class="caller small"><span class="ava">${icon('person')}</span><h2>Số lạ</h2><p>${o.state || 'Đang nói chuyện'}</p></div><div class="talk">${lines.join('')}</div><div class="acts">${o.foot || ''}</div></div>`, { cls: 'dark', ...o });

  // The pending transfer, with the 24 hours drawn as 24 blocks.
  const waiting = (o) => phone(`${nav('Lệnh chuyển tiền')}<div class="ph-body">
    <div data-k="sum"><span class="state">${o.state || 'Đang trong thời gian chờ'}</span><div class="amount" style="margin:7px 0 20px"><span data-k="amount">${vnd(o.amount)}</span><i>đ</i></div></div>
    <div class="box" data-k="to"><div class="row"><span class="ava">${initials(o.payee)}</span><span><b>${esc(o.payee)}</b><small>${o.note || 'Người nhận mới, tài khoản •••• 6812'}</small></span></div>
      <div class="row" style="display:block"><div class="clock"><small>Tiền rời tài khoản sau</small><b data-k="left">${o.left || '23:41:07'}</b></div><div style="height:12px"></div>${hours(o.hours ?? 23.68)}</div></div>
    <div style="flex:1"></div>
    ${o.ask === false ? '' : `<div class="ask" data-k="ask"><div class="hd">${logo()}<span>Second Thought<small>Trợ lý AI của HoaTam Bank</small></span></div><p>${o.ask || 'Trong lúc chờ, cho tôi hỏi bà một câu được không ạ?'}</p><button class="btn pri" data-act="answer" data-k="askbtn">Trả lời</button></div>`}
  </div>`, o);

  const pair = (claimed, held, ok, who = 'Bà') => `<div class="pair ${ok ? 'yes' : 'no'}" data-k="pair"><div data-k="p1"><small>${who} nói tên con là</small><b>${esc(claimed)}</b></div><div class="cut"></div><div data-k="p2"><small>Chủ tài khoản nhận</small><b>${esc(held)}</b></div><div class="verdict" data-k="p3">${icon(ok ? 'check' : 'x')}${ok ? 'Hai tên khớp nhau' : 'Hai tên không khớp'}</div></div>`;

  // A conversation; items are ready-made markup so the prototype and the film can add to it.
  const chat = (items, o = {}) => phone(`${navST()}<div class="ph-body"><div class="talk" data-k="talk">${items.join('')}</div>${o.foot ?? `<div class="type" data-k="type"><span>Nói hoặc gõ câu trả lời</span><i class="go">${icon('mic')}</i></div>`}</div>`, o);

  const hold = (o = {}) => phone(`<div class="ph-body"><div class="bars" data-k="bars"><i></i><i></i></div>
    <h2 data-k="h">Khoan đã,<br>${o.who || 'bà ơi.'}</h2><p data-k="lead">Kẻ gian hay dặn:</p>${said('me', `“${o.line || 'Ngân hàng hỏi thì cứ nói chuyển cho con làm nhà.'}”`, 'line')}
    <p class="q" data-k="q">${o.q || 'Có ai dặn bà nói như vậy không ạ?'}</p>
    <div class="acts" data-k="acts"><button class="btn pri" data-act="told" data-k="yes">Có, họ dặn tôi</button><button class="btn sec" data-act="nobody">Không có ai dặn</button><button class="btn ghost" data-act="skip">Tôi chưa muốn trả lời</button></div></div>`, { cls: 'hold', ...o });

  const told = (card) => `<div class="told" data-k="told"><small>Kẻ gian thường nói tiếp</small><p>“${esc(card.nextLine)}”</p><p>${esc(card.truth)}</p></div>`;

  const paper = () => `<figure class="paper" data-k="paper"><div class="org">CƠ QUAN … (giả mạo)</div><h3>LỆNH BẮT TẠM GIAM</h3><mark data-k="m1">Yêu cầu bà Nguyễn Thị Lan chuyển ngay 500.000.000 đồng vào tài khoản tạm giữ</mark> để phục vụ điều tra. Nghiêm cấm tiết lộ, <mark data-k="m2">phải giữ bí mật tuyệt đối.</mark><br><br><br><span class="stamp">GIẤY GIẢ<br>MÔ PHỎNG</span></figure>`;
  const doc = (st, o = {}) => phone(`${navST()}<div class="ph-body" style="gap:18px">${paper()}<div class="box" style="padding:5px 18px"><ul class="found" data-k="found">${st.signals.filter((s) => s.source === 'document').map((s) => `<li>${icon('x')}<span>${esc(s.label)}</span></li>`).join('')}</ul></div>
    <div class="told"><p>Công an không yêu cầu người dân chuyển tiền để điều tra.</p></div><div style="flex:1"></div><button class="btn pri" data-act="handover">Nói chuyện với người thật</button></div>`, o);

  const handed = (o = {}) => phone(`${navST()}<div class="ph-body" style="gap:14px"><div style="padding:16px 4px 4px"><h2 style="text-wrap:balance;font-size:32px;font-weight:680;letter-spacing:-.045em;line-height:1.1">Có người thật lo cùng bà rồi</h2><p style="margin-top:10px;color:var(--ink-2)">Tiền vẫn trong tài khoản của bà. Lệnh vẫn đang chờ.</p></div>
    <div class="box"><div class="row"><span class="ava" style="background:var(--brand-soft);color:var(--brand)">QM</span><span><b>Trần Quang Minh</b><small>Chuyên viên phòng chống gian lận</small></span></div><div class="row"><span class="ava">${icon('paper')}</span><span><b>Anh Minh đã có đủ ghi chép</b><small>Bà không cần kể lại từ đầu</small></span></div><div class="row"><span class="ava">${icon('clock')}</span><span><b>Hẹn gặp 08:30 sáng mai</b><small>Chi nhánh HoaTam Bank, quầy 02</small></span></div></div>
    <div style="flex:1"></div><button class="btn pri" data-act="hotline">${icon('phone')}Gọi tổng đài ngân hàng</button><button class="btn sec" data-act="family" aria-pressed="${!!o.family}">${o.family ? `${icon('check')}Đã nhắn cho chị Hà` : 'Báo cho con gái, chị Hà'}</button></div>`, o);

  const matched = (o = {}) => phone(`${nav('Lệnh chuyển tiền')}<div class="ph-body"><span class="state">Đang trong thời gian chờ</span><div class="amount" style="margin:7px 0 20px">${vnd(o.amount)}<i>đ</i></div>${pair(o.claimed, o.payee, true, 'Bác')}<div style="height:14px"></div><div class="box"><div class="row" style="display:block"><div class="clock"><small>Tiền rời tài khoản sau</small><b>${o.left || '23:39:52'}</b></div><div style="height:12px"></div>${hours(23.66)}</div></div><div style="flex:1"></div><p class="sayso" style="margin-bottom:16px">Bác không cần làm gì thêm. Lệnh chờ như bình thường.</p><button class="btn sec">Về trang chủ</button></div>`, o);

  const ACTS = [['hook', 'Mồi nhử'], ['pressure', 'Áp lực'], ['isolation', 'Cô lập'], ['cover', 'Che đậy'], ['route', 'Dòng tiền']];
  const SOURCE = { facts: 'Dữ kiện ngân hàng', text: 'Lời khách', document: 'Giấy tờ khách gửi', tap: 'Nút bấm', payee_name: 'So tên người nhận', silence: 'Không trả lời' };
  const TAG = { keep_waiting: '', offer_extend: 'more', handover: 'hand' };
  // Only the words that matter from a long document; the full text stays in the case.
  const KEY = { authority_check: ['Yêu cầu bà Nguyễn Thị Lan chuyển ngay 500.000.000 đồng vào ', 'tài khoản tạm giữ để phục vụ điều tra', ''], secrecy: ['Nghiêm cấm tiết lộ, ', 'phải giữ bí mật tuyệt đối', ''], authority_named: ['', 'LỆNH BẮT TẠM GIAM', ''] };
  const quote = (s, facts) => {
    if (s.id === 'payee_mismatch') return `Khách nói <mark>${esc(s.quote)}</mark>, tài khoản nhận đứng tên <mark>${esc(facts.payeeName)}</mark>`;
    if (s.source === 'document' && s.quote.startsWith('CƠ QUAN') && KEY[s.id]) { const [a, b, c] = KEY[s.id]; return `<q>${a}<mark>${b}</mark>${c}</q>`; }
    return s.quote ? `<q>${esc(s.quote)}</q>` : '';
  };
  const ORDER = { hard: 0, strong: 1, weak: 2 };
  const evidence = (st) => [...st.signals].sort((a, b) => ORDER[a.level] - ORDER[b.level]).map((s, i) => { const q = quote(s, st.facts); return `<li class="ev ${s.level}" data-k="ev${i}"><i class="dot"></i><b>${esc(s.label)}</b><small>${SOURCE[s.source] || ''}</small>${q ? (q.startsWith('<q>') ? q : `<span style="grid-column:2;margin-top:4px;color:var(--ink-2)">${q}</span>`) : ''}</li>`; }).join('');
  const acts = (st) => `<ul class="acts5" data-k="acts5">${ACTS.map(([id, n]) => { const c = st.signals.filter((s) => s.act === id).length; return `<li class="${c ? 'on' : ''}" data-act5="${id}">${n}<span>${c || ''}</span></li>`; }).join('')}</ul>`;

  const PICKS = [['hold', 'Giữ lệnh, hẹn gặp tại chi nhánh', '08:30 sáng mai, quầy 02. Báo con gái nếu bà đồng ý.'], ['call', 'Gọi bà Lan qua số tổng đài', 'Lệnh vẫn chờ trong lúc nói chuyện.'], ['keep', 'Để chờ đủ 24 giờ như bình thường', 'Phải ghi lý do. Không cho tiền đi sớm.']];
  const desk = (st, o = {}) => `<div class="desk" data-k="desk"><div class="desk-top">${logo()}<span>Second Thought</span><span class="sep">/</span><small>Hồ sơ ST-2026-0841</small><span class="sp"></span><span class="tag ${TAG[st.result]}" data-k="tag">${window.ST_DATA.RESULTS[st.result]}</span><span class="ava" style="margin-left:8px">QM</span><small>Trần Quang Minh</small></div>
    <div class="desk-hero" data-k="hero"><div><h1>Bà Nguyễn Thị Lan, 64 tuổi</h1><p>Chuyển <b class="num">${vnd(st.facts.amount + (st.facts.otherNewPayeeTotal24h || 0))} đ</b>${st.facts.otherNewPayeeTotal24h ? ' chia nhỏ' : ''} cho <b>${esc(st.facts.payeeName)}</b>, người nhận mới</p></div><div><div class="clock"><small>Thời gian chờ còn lại</small><b>21:08:44</b></div>${hours(21.15)}</div></div>
    ${acts(st)}<div class="desk-main"><section><h2>${st.signals.length} bằng chứng</h2><ul data-k="evs">${evidence(st)}</ul></section>
    <section data-k="decide"><h2>Quyết định của anh Minh</h2><div class="pick">${PICKS.map(([id, b, s]) => `<button data-pick="${id}" data-k="pick-${id}" aria-pressed="${o.pick === id}"><b>${b}</b><small>${s}</small></button>`).join('')}</div>${o.done ? `<div class="done" data-k="done">${icon('check')}<span>${o.done}</span></div>` : '<button class="btn pri" data-act="confirm" data-k="confirm">Xác nhận</button>'}<p class="foot">Second Thought chỉ gom bằng chứng, không chuyển tiền, không cho tiền đi sớm.</p></section></div></div>`;

  window.STUI = { esc, vnd, icon, logo, hours, phone, nav, navST, said, chips, ring, call, waiting, pair, chat, hold, told, paper, doc, handed, matched, evidence, acts, desk, ACTS, SOURCE, TAG };
})();
