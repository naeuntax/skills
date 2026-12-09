(() => {
  // 스크립트가 돌 때만 인쇄·크게 보기를 보인다(오토 공문처럼 스크립트를 막는 곳에서는 숨는다)
  document.documentElement.classList.add('js');
  document.getElementById('print').addEventListener('click', () => window.print());

  // 크게 보기
  const viewer = document.getElementById('viewer');
  const vImg = document.getElementById('viewer-img');
  const vTitle = document.getElementById('viewer-title');
  document.querySelectorAll('.open-image').forEach(btn => btn.addEventListener('click', () => {
    const img = btn.querySelector('img');
    vImg.src = img.src; vImg.alt = img.alt;
    vTitle.textContent = btn.closest('figure').querySelector('figcaption span').textContent;
    if (viewer.showModal) viewer.showModal(); else window.open(img.src);
  }));
  // 그림 아래 '크게 보기' 글자를 눌러도 연다
  document.querySelectorAll('.shot .zoom').forEach(z => z.addEventListener('click', () => {
    z.closest('figure').querySelector('.open-image').click();
  }));
  document.getElementById('viewer-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', e => { if (e.target === viewer) viewer.close(); });
})();
