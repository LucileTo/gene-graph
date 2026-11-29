// Obsidian-like graph: click a node to highlight it and its links, the rest fades out.
// __DATA__ is replaced by the nodes and links of the graph.
const data = __DATA__;
const HIGHLIGHT = '#7b4fd6';
const FADED = 0.12;

const neighbors = {}, linksOf = {};
data.nodes.forEach(n => { neighbors[n.id] = new Set(); linksOf[n.id] = new Set(); });
data.links.forEach(l => {
  neighbors[l.source].add(l.target); neighbors[l.target].add(l.source);
  linksOf[l.source].add(l); linksOf[l.target].add(l);
});

let selected = null;
const isActive = n => selected === null || n.id === selected || neighbors[selected].has(n.id);
// Obsidian sizes a node by its number of links (power < 0.5: the big nodes shrink more)
const radius = n => 1.8 * Math.pow(neighbors[n.id].size + 1, 0.45);

let fitted = false;
const graph = ForceGraph()(document.getElementById('graph'))
  .graphData(data)
  .backgroundColor('#ffffff')
  .autoPauseRedraw(false)
  .nodeLabel('name')
  .nodeCanvasObject((n, ctx, scale) => {
    ctx.globalAlpha = isActive(n) ? 1 : FADED;
    ctx.beginPath();
    ctx.arc(n.x, n.y, radius(n), 0, 2 * Math.PI);
    ctx.fillStyle = n.color;
    ctx.fill();
    // Labels when zoomed in, or for the highlighted nodes
    if (scale > 1.5 || (selected !== null && isActive(n))) {
      ctx.font = `${12 / scale}px sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'top';
      ctx.fillStyle = '#222222';
      ctx.fillText(n.name, n.x, n.y + radius(n) + 2 / scale);
    }
    ctx.globalAlpha = 1;
  })
  .nodePointerAreaPaint((n, color, ctx) => {
    ctx.beginPath();
    ctx.arc(n.x, n.y, radius(n), 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
  })
  .linkColor(l => selected === null ? '#c8c8c8'
                  : linksOf[selected].has(l) ? HIGHLIGHT : `rgba(200, 200, 200, ${FADED})`)
  .linkWidth(l => selected !== null && linksOf[selected].has(l) ? 2 : 1)
  .onNodeClick(n => { selected = selected === n.id ? null : n.id; })
  .onBackgroundClick(() => { selected = null; })
  // Fit the view once, when the layout is first stable
  .cooldownTime(4000)
  .onEngineStop(() => { if (!fitted) { fitted = true; graph.zoomToFit(400, 20); } });

// Repulsion grows with the number of links: the big mechanism nodes push the others further away
graph.d3Force('charge').strength(n => -40 - 8 * neighbors[n.id].size).distanceMax(400);

// Light pull toward the middle (like Obsidian's center force): the separate groups stay close
let gravityNodes = [];
const gravity = alpha => gravityNodes.forEach(n => { n.vx -= n.x * 0.1 * alpha; n.vy -= n.y * 0.1 * alpha; });
gravity.initialize = nodes => { gravityNodes = nodes; };
graph.d3Force('gravity', gravity);

// The graph follows the size of the iframe
window.addEventListener('resize', () => graph.width(window.innerWidth).height(window.innerHeight));
