const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const homeView = $('#homeView');
const workspaceView = $('#workspaceView');
const generationModal = $('#generationModal');
const changeModal = $('#changeModal');
const toast = $('#toast');
const nodeContent = {
  start: ['Start deployment', 'Workflow trigger'],
  environment: ['Environment check', 'Docker 24+ · Requirements verified'],
  dependencies: ['Install dependencies', 'Dependencies resolved from source'],
  build: ['Build Docker image', 'Section 4.2 · docker-guide.pdf'],
  container: ['Start container', 'Section 4.3 · docker-guide.pdf'],
  troubleshoot: ['Build failed?', 'Troubleshooting branch'],
  health: ['Verify health endpoint', 'Final verification check']
};

function showToast(message) {
  toast.querySelector('p').textContent = message;
  toast.classList.add('show');
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove('show'), 2400);
}

function openWorkspace(name = 'Docker Production Deployment') {
  $('#workspaceName').textContent = name;
  $('#mainWorkflowTitle').textContent = name;
  homeView.hidden = true;
  workspaceView.hidden = false;
  document.body.style.overflow = 'hidden';
  window.scrollTo(0, 0);
}

function goHome() {
  workspaceView.hidden = true;
  homeView.hidden = false;
  generationModal.hidden = true;
  document.body.style.overflow = '';
}

function startGeneration(name) {
  const steps = $$('#generationSteps > div');
  steps.forEach((step, index) => {
    step.className = index === 0 ? 'active' : '';
    $('.step-status', step).textContent = index === 0 ? 'Working' : 'Waiting';
  });
  generationModal.hidden = false;
  $('#progressBar').style.width = '12%';
  $('#progressLabel').textContent = '12%';
  const progress = [
    { pct: 28, label: 'Extracted 28 sections', step: 0 },
    { pct: 49, label: 'Identified 16 actionable steps', step: 1 },
    { pct: 70, label: 'Detected 3 decision points', step: 2 },
    { pct: 91, label: 'Generating 12 workflow nodes', step: 3 },
    { pct: 100, label: 'Workspace ready', step: 4 }
  ];
  progress.forEach((item, idx) => setTimeout(() => {
    steps.forEach((step, sidx) => {
      if (sidx < item.step) { step.className = 'complete'; $('.step-status', step).textContent = 'Complete'; }
      else if (sidx === item.step && item.step < 4) { step.className = 'active'; $('.step-status', step).textContent = 'Working'; }
    });
    $('#generationSubtitle').textContent = item.label;
    $('#progressBar').style.width = `${item.pct}%`;
    $('#progressLabel').textContent = `${item.pct}%`;
    if (item.step === 4) {
      steps.forEach(step => { step.className = 'complete'; $('.step-status', step).textContent = 'Complete'; });
      setTimeout(() => { generationModal.hidden = true; openWorkspace(name); }, 450);
    }
  }, 460 + idx * 580));
}

$$('[data-home]').forEach(btn => btn.addEventListener('click', goHome));
$$('[data-open-workspace]').forEach(btn => btn.addEventListener('click', () => openWorkspace()));
$$('[data-example]').forEach(btn => btn.addEventListener('click', () => startGeneration(btn.dataset.example)));
$('#newWorkspace').addEventListener('click', () => $('#fileInput').click());
$('#fileInput').addEventListener('change', event => {
  if (event.target.files[0]) startGeneration(event.target.files[0].name.replace(/\.[^.]+$/, ''));
});
const uploadCard = $('#uploadCard');
['dragenter','dragover'].forEach(type => uploadCard.addEventListener(type, event => { event.preventDefault(); uploadCard.classList.add('dragging'); }));
['dragleave','drop'].forEach(type => uploadCard.addEventListener(type, event => { event.preventDefault(); uploadCard.classList.remove('dragging'); }));
uploadCard.addEventListener('drop', event => { const file = event.dataTransfer.files[0]; if (file) startGeneration(file.name.replace(/\.[^.]+$/, '')); });

$('#themeToggle').addEventListener('click', () => document.body.classList.toggle('dark-home'));

function activateTab(name) {
  $$('.view-tabs button').forEach(btn => btn.classList.toggle('active', btn.dataset.tab === name));
  $$('.workspace-main .panel').forEach(panel => panel.classList.remove('active'));
  $(`#${name}Panel`).classList.add('active');
}
$$('.view-tabs button').forEach(btn => btn.addEventListener('click', () => activateTab(btn.dataset.tab)));
$$('[data-tab-target]').forEach(btn => btn.addEventListener('click', () => activateTab(btn.dataset.tabTarget)));

$$('.canvas-node').forEach(node => node.addEventListener('click', () => {
  $$('.canvas-node').forEach(n => n.classList.remove('selected'));
  node.classList.add('selected');
  const [title, source] = nodeContent[node.dataset.node];
  $('#contextChip').innerHTML = `<i>⬡</i> ${title} <b>×</b>`;
  const msg = document.createElement('div');
  msg.className = 'message ai';
  msg.innerHTML = `<i>✦</i><div><p>Context switched to <strong>${title}</strong>. I’ll use ${source} when answering your next question.</p></div>`;
  $('#chatStream').append(msg);
  $('#chatStream').scrollTop = $('#chatStream').scrollHeight;
}));

let zoom = 100;
function setZoom(value) { zoom = Math.max(70, Math.min(125, value)); $('#workflowStage').style.transform = `scale(${zoom / 100})`; $('#zoomValue').textContent = `${zoom}%`; }
$('#zoomIn').addEventListener('click', () => setZoom(zoom + 10));
$('#zoomOut').addEventListener('click', () => setZoom(zoom - 10));
$('#fitCanvas').addEventListener('click', () => setZoom(90));

$('#startWorking').addEventListener('click', event => {
  event.currentTarget.innerHTML = '✓&nbsp; Working now';
  event.currentTarget.style.background = '#269c79';
  showToast('Execution started · Build Docker image is active');
});
$('#exportBtn').addEventListener('click', () => {
  const data = { name: $('#workspaceName').textContent, version: 1, nodes: Object.keys(nodeContent), sourceIncluded: false };
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const link = document.createElement('a'); link.href = URL.createObjectURL(blob); link.download = 'flowpilot-workflow.json'; link.click(); URL.revokeObjectURL(link.href);
  showToast('Workflow JSON exported without private source files');
});
$('#shareBtn').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(location.href); showToast('Private share link copied'); }
  catch { showToast('Share link ready'); }
});

$('#changePreview').addEventListener('click', () => changeModal.hidden = false);
$$('[data-close-change]').forEach(btn => btn.addEventListener('click', () => changeModal.hidden = true));
$('#applyChange').addEventListener('click', () => {
  changeModal.hidden = true;
  showToast('Workflow updated · Existing progress preserved');
  $('#changePreview').innerHTML = '<span>✓</span><div><strong>Change applied</strong><small>Troubleshooting checklist added</small></div><b>✓</b>';
});

$$('[data-copy]').forEach(btn => btn.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(btn.dataset.copy); btn.textContent = 'Copied'; }
  catch { btn.textContent = 'Select'; }
}));

$$('.suggestion-chips button').forEach(btn => btn.addEventListener('click', () => { $('#chatInput').value = btn.textContent; $('#chatInput').focus(); }));
$('#chatForm').addEventListener('submit', event => {
  event.preventDefault();
  const input = $('#chatInput'); const text = input.value.trim(); if (!text) return;
  const user = document.createElement('div'); user.className = 'message user'; user.innerHTML = `<div>${text.replace(/[<>]/g, '')}</div>`; $('#chatStream').append(user); input.value = '';
  setTimeout(() => {
    const ai = document.createElement('div'); ai.className = 'message ai'; ai.innerHTML = '<i>✦</i><div><p>Based on the current node and linked source, I’d verify the build context first, then inspect the Docker daemon logs. The original document’s troubleshooting section supports that order.</p><div class="evidence-link"><span>▤</span><div><strong>docker-guide.pdf</strong><small>Troubleshooting · Page 19</small></div><button data-tab-target="source">View</button></div></div>';
    $('#chatStream').append(ai); $('#chatStream').scrollTop = $('#chatStream').scrollHeight;
    $('[data-tab-target]', ai).addEventListener('click', () => activateTab('source'));
  }, 500);
  $('#chatStream').scrollTop = $('#chatStream').scrollHeight;
});
$('#chatInput').addEventListener('keydown', event => { if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') $('#chatForm').requestSubmit(); });

window.addEventListener('keydown', event => { if (event.key === 'Escape') { changeModal.hidden = true; generationModal.hidden = true; } });
