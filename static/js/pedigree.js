/**
 * Pedigree tree renderer — MBC Madagascar Boerboel Club
 * Renders a 4-generation pedigree tree from JSON data.
 */

(function () {
  'use strict';

  const data = window.PEDIGREE_DATA;
  const container = document.getElementById('pedigree-tree');
  if (!container || !data) return;

  /**
   * Collect all generations from the pedigree data.
   * Returns an array of columns, each column is an array of nodes at that depth.
   * Gen 0 = subject, Gen 1 = parents, Gen 2 = grandparents, Gen 3 = great-grandparents
   */
  function collectGenerations(node, gen, result) {
    if (!result[gen]) result[gen] = [];
    result[gen].push(node);
    if (node && node.pere) collectGenerations(node.pere, gen + 1, result);
    else if (gen < 3)      collectGenerations(null,     gen + 1, result);
    if (node && node.mere) collectGenerations(node.mere, gen + 1, result);
    else if (gen < 3)      collectGenerations(null,     gen + 1, result);
    return result;
  }

  /**
   * Build the visual tree as nested HTML using a recursive approach.
   * Each node is surrounded by a wrapper that shows the two parent branches.
   */
  function buildTree(node, depth) {
    if (depth === 0) {
      return nodeHtml(node);
    }

    const hasFather = node && node.pere;
    const hasMother = node && node.mere;

    const fatherBranch = buildTree(hasFather ? node.pere : null, depth - 1);
    const motherBranch = buildTree(hasMother ? node.mere : null, depth - 1);

    return `
      <div class="ped-branch">
        <div class="ped-parents">
          <div class="ped-parent-slot">${fatherBranch}</div>
          <div class="ped-parent-slot">${motherBranch}</div>
        </div>
        <div class="ped-connector-wrap">
          <span class="ped-line"></span>
        </div>
        <div class="ped-self">
          ${nodeHtml(node)}
        </div>
      </div>`;
  }

  function nodeHtml(node) {
    if (!node) {
      return `<div class="ped-node unknown"><span class="ped-name">Inconnu(e)</span></div>`;
    }
    const sexClass = node.sexe === 'M' ? 'male' : 'female';
    const dob = node.date_naissance ? formatDate(node.date_naissance) : '';
    const link = node.id ? `/chiens/${node.id}` : '#';
    return `
      <a href="${link}" class="ped-node ${sexClass} text-decoration-none" title="${node.nom}">
        <span class="ped-name">${escHtml(node.nom)}</span>
        <span class="ped-num">${escHtml(node.numero || '')}</span>
        ${dob ? `<span class="ped-dob">né(e) ${dob}</span>` : ''}
        ${node.couleur ? `<span class="ped-dob">${escHtml(node.couleur)}</span>` : ''}
      </a>`;
  }

  function escHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function formatDate(iso) {
    if (!iso) return '';
    const [y, m, d] = iso.split('-');
    const mois = ['', 'janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin',
                  'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
    return `${parseInt(d)} ${mois[parseInt(m)]} ${y}`;
  }

  // ── Render ──────────────────────────────────────────────────────────────────
  // We display left-to-right: ancestors on the left, subject on the right
  // Build the tree with depth = 3 (4 generations total)
  container.innerHTML = `
    <style>
      .ped-branch {
        display: flex;
        flex-direction: row-reverse;
        align-items: center;
        gap: 0;
      }
      .ped-self {
        flex-shrink: 0;
      }
      .ped-connector-wrap {
        display: flex;
        align-items: center;
        width: 20px;
        position: relative;
      }
      .ped-line {
        display: block;
        width: 20px;
        border-top: 2px solid #cbd5e1;
      }
      .ped-parents {
        display: flex;
        flex-direction: column;
        gap: 8px;
        position: relative;
      }
      .ped-parents::before {
        content: '';
        position: absolute;
        right: 0;
        top: calc(25% + 4px);
        bottom: calc(25% + 4px);
        width: 2px;
        background: #cbd5e1;
      }
      .ped-parent-slot {
        display: flex;
        flex-direction: row-reverse;
        align-items: center;
      }
    </style>
    ${buildTree(data, 3)}
  `;

})();
