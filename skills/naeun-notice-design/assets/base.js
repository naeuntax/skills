(() => {
  // 스크립트가 돌 때만 인쇄 버튼을 보인다(오토 공문처럼 스크립트를 막는 곳에서는 숨는다)
  document.documentElement.classList.add('js');
  document.getElementById('print').addEventListener('click', () => window.print());

  // 크게 보기는 스크립트 없이 열리고 닫힌다(base.css). 여기서는 Esc로 닫는 것만 보탠다
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    document.querySelectorAll('.zoom-toggle:checked').forEach(t => { t.checked = false; t.focus(); });
  });
})();
