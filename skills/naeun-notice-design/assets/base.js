(() => {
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
  document.getElementById('viewer-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', e => { if (e.target === viewer) viewer.close(); });
})();
