/**
 * LeadScraper — Frontend Logic
 * Handles form submission, progress polling, results rendering, and export.
 */

(function () {
    'use strict';

    // --- DOM Elements ---
    const scrapeForm = document.getElementById('scrape-form');
    const scrapeBtn = document.getElementById('scrape-btn');
    const progressSection = document.getElementById('progress-section');
    const progressBar = document.getElementById('progress-bar');
    const progressLabel = document.getElementById('progress-label');
    const progressCount = document.getElementById('progress-count');
    const progressMessage = document.getElementById('progress-message');
    const resultsSection = document.getElementById('results-section');
    const resultsTbody = document.getElementById('results-tbody');
    const resultCount = document.getElementById('result-count');
    const exportCsvBtn = document.getElementById('export-csv-btn');
    const exportXlsxBtn = document.getElementById('export-xlsx-btn');

    // Stats
    const statTotal = document.getElementById('stat-total');
    const statNoWebsite = document.getElementById('stat-no-website');
    const statHasEmail = document.getElementById('stat-has-email');
    const statHasPhone = document.getElementById('stat-has-phone');
    const statHasSocials = document.getElementById('stat-has-socials');

    let currentResults = [];
    let pollInterval = null;

    // --- Form Submit ---
    scrapeForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const query = document.getElementById('query').value.trim();
        const location = document.getElementById('location').value.trim();
        const maxResults = document.getElementById('max_results').value;
        const scrapeEmails = document.getElementById('scrape_emails').checked;

        if (!query || !location) return;

        // Reset UI
        scrapeBtn.disabled = true;
        scrapeBtn.classList.add('btn-loading');
        scrapeBtn.innerHTML = 'Scraping...';
        progressSection.classList.remove('hidden');
        resultsSection.classList.add('hidden');
        progressBar.style.width = '0%';
        progressLabel.textContent = 'Starting scrape...';
        progressCount.textContent = `0 / ${maxResults}`;
        progressMessage.textContent = '';
        currentResults = [];

        try {
            const res = await fetch('/api/scrape', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query,
                    location,
                    max_results: parseInt(maxResults),
                    scrape_emails: scrapeEmails
                })
            });

            const data = await res.json();
            if (data.error) {
                alert(data.error);
                resetButton();
                return;
            }

            // Start polling for status
            startPolling();

        } catch (err) {
            alert('Failed to start scrape: ' + err.message);
            resetButton();
        }
    });

    // --- Polling ---
    function startPolling() {
        if (pollInterval) clearInterval(pollInterval);
        pollInterval = setInterval(pollStatus, 1500);
    }

    async function pollStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();

            const pct = data.total > 0 ? Math.round((data.progress / data.total) * 100) : 0;
            progressBar.style.width = pct + '%';
            progressLabel.textContent = data.running ? 'Scraping in progress...' : 'Complete';
            progressCount.textContent = `${data.progress} / ${data.total}`;
            progressMessage.textContent = data.message || '';

            if (!data.running) {
                clearInterval(pollInterval);
                pollInterval = null;
                resetButton();

                if (data.results && data.results.length > 0) {
                    currentResults = data.results;
                    renderResults(data.results);
                } else {
                    progressLabel.textContent = 'No results found';
                }
            }
        } catch (err) {
            // Silently retry
        }
    }

    // --- Render Results ---
    function renderResults(results) {
        resultsSection.classList.remove('hidden');
        resultCount.textContent = `(${results.length})`;

        // Stats
        const total = results.length;
        const noWebsite = results.filter(r => !r.has_website).length;
        const hasEmail = results.filter(r => r.email && r.email.length > 0).length;
        const hasPhone = results.filter(r => r.phone && r.phone.length > 0).length;
        const hasSocials = results.filter(r => (r.facebook || r.instagram || r.whatsapp_direct) && !r.has_website).length;

        statTotal.textContent = total;
        statNoWebsite.textContent = noWebsite;
        statHasEmail.textContent = hasEmail;
        statHasPhone.textContent = hasPhone;
        statHasSocials.textContent = hasSocials;

        // Table
        resultsTbody.innerHTML = '';
        results.forEach((biz, idx) => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${idx + 1}</td>
                <td class="cell-name">${escapeHtml(biz.name || '—')}</td>
                <td>${escapeHtml(biz.category || '—')}</td>
                <td class="cell-phone">${escapeHtml(biz.phone || '—')}</td>
                <td class="cell-link">
                    ${biz.website
                        ? `<a href="${escapeHtml(biz.website)}" target="_blank" rel="noopener">${truncate(biz.website, 30)}</a>`
                        : '<span class="badge badge-red">No Website</span>'
                    }
                </td>
                <td>
                    ${biz.facebook
                        ? `<a class="social-btn social-facebook" href="${escapeHtml(biz.facebook)}" target="_blank" rel="noopener">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                            Facebook
                           </a>`
                        : '<span class="no-data">—</span>'
                    }
                </td>
                <td>
                    ${biz.instagram
                        ? `<a class="social-btn social-instagram" href="${escapeHtml(biz.instagram)}" target="_blank" rel="noopener">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zM12 0C8.741 0 8.333.014 7.053.072 2.695.272.273 2.69.073 7.052.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98C8.333 23.986 8.741 24 12 24c3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.014 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z"/></svg>
                            Instagram
                           </a>`
                        : '<span class="no-data">—</span>'
                    }
                </td>
                <td class="cell-link">
                    ${biz.email
                        ? `<a href="mailto:${escapeHtml(biz.email)}">${escapeHtml(biz.email)}</a>`
                        : '<span class="no-data">—</span>'
                    }
                </td>
                <td title="${escapeHtml(biz.address || '')}">${escapeHtml(truncate(biz.address || '—', 35))}</td>
                <td>
                    ${biz.whatsapp_link
                        ? `<a class="whatsapp-btn" href="${escapeHtml(biz.whatsapp_link)}" target="_blank" rel="noopener">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.297-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347z"/><path d="M12 0C5.373 0 0 5.373 0 12c0 2.625.846 5.059 2.284 7.034L.789 23.492a.5.5 0 00.611.611l4.458-1.495A11.952 11.952 0 0012 24c6.627 0 12-5.373 12-12S18.627 0 12 0zm0 22c-2.326 0-4.48-.751-6.237-2.026l-.436-.328-2.89.969.969-2.89-.328-.436A9.953 9.953 0 012 12C2 6.477 6.477 2 12 2s10 4.477 10 10-4.477 10-10 10z"/></svg>
                            Chat
                           </a>`
                        : '<span class="no-data">—</span>'
                    }
                </td>
            `;
            resultsTbody.appendChild(tr);
        });

        // Smooth scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // --- Export ---
    exportCsvBtn.addEventListener('click', () => exportResults('csv'));
    exportXlsxBtn.addEventListener('click', () => exportResults('xlsx'));

    async function exportResults(format) {
        if (!currentResults.length) {
            alert('No results to export.');
            return;
        }

        try {
            const res = await fetch('/api/export', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ format, results: currentResults })
            });

            if (!res.ok) {
                const err = await res.json();
                alert(err.error || 'Export failed.');
                return;
            }

            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `leads.${format}`;
            document.body.appendChild(a);
            a.click();
            setTimeout(() => {
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            }, 100);
        } catch (err) {
            alert('Export failed: ' + err.message);
        }
    }

    // --- Helpers ---
    function resetButton() {
        scrapeBtn.disabled = false;
        scrapeBtn.classList.remove('btn-loading');
        scrapeBtn.innerHTML = `
            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 3 21 3 21 8"></polyline><line x1="4" y1="20" x2="21" y2="3"></line><polyline points="21 16 21 21 16 21"></polyline><line x1="15" y1="15" x2="21" y2="21"></line><line x1="4" y1="4" x2="9" y2="9"></line></svg>
            Start Scraping`;
    }

    function escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    function truncate(str, max) {
        if (!str) return '';
        return str.length > max ? str.substring(0, max) + '…' : str;
    }

})();
