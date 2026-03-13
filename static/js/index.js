(function() {
    const bootstrap = window.PLANTAI_BOOTSTRAP || {};

    function showStatus(elementId, message, type = 'info') {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = message;
            element.className = `webcam-status ${type}`;
            element.style.display = 'block';
        }
    }

    function removePreview() {
        document.getElementById('fileInput').value = '';
        document.getElementById('preview-container').style.display = 'none';
    }

    window.removePreview = removePreview;

    const fieldContext = {
        lat: null,
        lon: null,
        temperature_c: null,
        humidity_pct: null,
        precipitation_mm: null,
        location: null,
        stores: [],
        risk_reason: null,
        hotspot: null
    };

    const authState = {
        user: bootstrap.authUser || null,
        oauthProviders: bootstrap.oauthProviders || {},
        skipped: localStorage.getItem('plantai_auth_skipped') === 'true'
    };

    function syncAuthGate() {
        const requiresGate = !authState.user && !authState.skipped;
        document.body.classList.toggle('auth-locked', requiresGate);
        const closeBtn = document.getElementById('authCloseBtn');
        if (closeBtn) closeBtn.style.display = requiresGate ? 'none' : 'inline-flex';
        return requiresGate;
    }

    function setAuthStatus(message, type = 'info') {
        const node = document.getElementById('authStatus');
        if (!node) return;
        node.textContent = message;
        node.className = `auth-status ${type}`;
        node.style.display = message ? 'block' : 'none';
    }

    function setAuthModal(open) {
        const modal = document.getElementById('authModalBackdrop');
        if (!modal) return;
        const requiresGate = syncAuthGate();
        if (!open && requiresGate) return;
        modal.classList.toggle('open', open);
        document.body.classList.toggle('auth-modal-open', open);
        modal.setAttribute('aria-hidden', open ? 'false' : 'true');
    }

    function renderAuthState() {
        const triggerBtn = document.getElementById('authTriggerBtn');
        const guestPanel = document.getElementById('authGuestPanel');
        const profilePanel = document.getElementById('authProfilePanel');
        const nameNode = document.getElementById('profileName');
        const emailNode = document.getElementById('profileEmail');
        const providerNode = document.getElementById('profileProvider');
        const avatarNode = document.getElementById('profileAvatar');

        if (authState.user) {
            if (triggerBtn) {
                triggerBtn.innerHTML = `
                    <span class="auth-avatar">${authState.user.name.charAt(0).toUpperCase()}</span>
                    <span class="auth-trigger-text">${authState.user.name}</span>
                `;
            }
            if (guestPanel) guestPanel.style.display = 'none';
            if (profilePanel) profilePanel.style.display = 'block';
            if (nameNode) nameNode.textContent = authState.user.name;
            if (emailNode) emailNode.textContent = authState.user.email;
            if (providerNode) providerNode.textContent = authState.user.auth_provider || 'password';
            if (avatarNode) avatarNode.textContent = authState.user.name.charAt(0).toUpperCase();
            localStorage.removeItem('plantai_auth_skipped');
            authState.skipped = false;
            syncAuthGate();
            return;
        }

        if (triggerBtn) {
            triggerBtn.innerHTML = `
                <i class="fas fa-user-circle"></i>
                <span class="auth-trigger-text">Login / Register</span>
            `;
        }
        if (guestPanel) guestPanel.style.display = 'grid';
        if (profilePanel) profilePanel.style.display = 'none';
        syncAuthGate();
    }

    async function submitAuthForm(endpoint, payload) {
        const res = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            throw new Error(data.error || 'Authentication request failed');
        }
        authState.user = data.user || null;
        authState.skipped = false;
        renderAuthState();
        setAuthStatus('Profile ready. Redirecting to workspace...', 'success');
        setTimeout(() => {
            setAuthModal(false);
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        }, 450);
    }

    function bindAuthUi() {
        const triggerBtn = document.getElementById('authTriggerBtn');
        const closeBtn = document.getElementById('authCloseBtn');
        const modal = document.getElementById('authModalBackdrop');
        const loginForm = document.getElementById('loginForm');
        const registerForm = document.getElementById('registerForm');
        const logoutBtn = document.getElementById('logoutBtn');
        const continueBtn = document.getElementById('continueToAppBtn');
        const skipBtn = document.getElementById('skipAuthBtn');
        const authTabs = document.querySelectorAll('.auth-tab');
        const socialButtons = document.querySelectorAll('.social-auth-btn');
        const emailTrigger = document.querySelector('.social-email-trigger');

        triggerBtn?.addEventListener('click', () => {
            setAuthStatus('');
            setAuthModal(true);
        });

        closeBtn?.addEventListener('click', () => setAuthModal(false));
        modal?.addEventListener('click', (event) => {
            if (event.target === modal) setAuthModal(false);
        });

        authTabs.forEach(tab => {
            tab.addEventListener('click', () => {
                authTabs.forEach(node => node.classList.remove('active'));
                tab.classList.add('active');
                const mode = tab.dataset.authTab;
                loginForm?.classList.toggle('auth-form-hidden', mode !== 'login');
                registerForm?.classList.toggle('auth-form-hidden', mode !== 'register');
                setAuthStatus('');
            });
        });

        emailTrigger?.addEventListener('click', () => {
            const loginTab = document.querySelector('.auth-tab[data-auth-tab="login"]');
            loginTab?.click();
        });

        loginForm?.addEventListener('submit', async(event) => {
            event.preventDefault();
            const formData = new FormData(loginForm);
            try {
                await submitAuthForm('/api/auth/login', {
                    email: formData.get('email'),
                    password: formData.get('password')
                });
                loginForm.reset();
            } catch (err) {
                setAuthStatus(err.message, 'error');
            }
        });

        registerForm?.addEventListener('submit', async(event) => {
            event.preventDefault();
            const formData = new FormData(registerForm);
            try {
                await submitAuthForm('/api/auth/register', {
                    name: formData.get('name'),
                    email: formData.get('email'),
                    password: formData.get('password')
                });
                registerForm.reset();
            } catch (err) {
                setAuthStatus(err.message, 'error');
            }
        });

        logoutBtn?.addEventListener('click', async() => {
            try {
                await fetch('/api/auth/logout', {
                    method: 'POST'
                });
                authState.user = null;
                authState.skipped = false;
                localStorage.removeItem('plantai_auth_skipped');
                renderAuthState();
                setAuthStatus('Logged out.', 'info');
                setAuthModal(true);
            } catch (err) {
                setAuthStatus('Logout failed. Try again.', 'error');
            }
        });

        continueBtn?.addEventListener('click', () => {
            setAuthModal(false);
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        });

        skipBtn?.addEventListener('click', () => {
            authState.skipped = true;
            localStorage.setItem('plantai_auth_skipped', 'true');
            syncAuthGate();
            setAuthModal(false);
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        });

        socialButtons.forEach(button => {
            button.addEventListener('click', async() => {
                const provider = button.dataset.provider;
                if (provider === 'google' && authState.oauthProviders.google) {
                    window.location.href = '/api/auth/oauth/google/start';
                    return;
                }
                if (provider === 'facebook' && authState.oauthProviders.facebook) {
                    window.location.href = '/api/auth/oauth/facebook/start';
                    return;
                }
                try {
                    const res = await fetch(`/api/auth/oauth/${provider}`);
                    const data = await res.json();
                    if (!res.ok) {
                        throw new Error(data.hint || data.error || 'Provider not configured');
                    }
                    setAuthStatus(data.message || `${provider} sign-in is ready for backend OAuth wiring.`, 'info');
                } catch (err) {
                    setAuthStatus(err.message, 'error');
                }
            });
        });

        renderAuthState();
        const params = new URLSearchParams(window.location.search);
        const authResult = params.get('auth');
        const authError = params.get('auth_error');
        if (authResult === 'google_success' || authResult === 'facebook_success') {
            const providerLabel = authResult.startsWith('facebook') ? 'Facebook' : 'Google';
            setAuthStatus(`${providerLabel} sign-in completed successfully. Redirecting to workspace...`, 'success');
            setAuthModal(true);
            params.delete('auth');
            window.history.replaceState({}, '', `${window.location.pathname}${params.toString() ? `?${params.toString()}` : ''}`);
            setTimeout(() => setAuthModal(false), 700);
        } else if (authError) {
            setAuthStatus(`Login failed: ${authError.replace(/_/g, ' ')}`, 'error');
            setAuthModal(true);
            params.delete('auth_error');
            window.history.replaceState({}, '', `${window.location.pathname}${params.toString() ? `?${params.toString()}` : ''}`);
        }
        if (syncAuthGate()) {
            setTimeout(() => setAuthModal(true), 500);
        }
    }

    function getOrCreateDeviceId() {
        const key = 'plantai_device_id';
        let id = localStorage.getItem(key);
        if (!id) {
            const generated = (window.crypto && window.crypto.randomUUID) ?
                window.crypto.randomUUID() :
                `${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
            id = generated;
            localStorage.setItem(key, id);
        }
        return id;
    }

    function getAdminToken() {
        const input = document.getElementById('adminTokenInput');
        const key = 'plantai_admin_token';
        if (input && input.value.trim()) {
            localStorage.setItem(key, input.value.trim());
            return input.value.trim();
        }
        const stored = localStorage.getItem(key) || '';
        if (input && stored && !input.value) input.value = stored;
        return stored;
    }

    function syncHiddenLocationInputs() {
        const lat = document.getElementById('userLatInput');
        const lon = document.getElementById('userLonInput');
        const temp = document.getElementById('userTempInput');
        const humidity = document.getElementById('userHumidityInput');
        const precipitation = document.getElementById('userPrecipitationInput');
        const loc = document.getElementById('userLocationInput');
        const device = document.getElementById('deviceIdInput');
        if (!lat || !lon || !temp || !humidity || !precipitation || !loc || !device) return;
        lat.value = fieldContext.lat ?? '';
        lon.value = fieldContext.lon ?? '';
        temp.value = fieldContext.temperature_c ?? '';
        humidity.value = fieldContext.humidity_pct ?? '';
        precipitation.value = fieldContext.precipitation_mm ?? '';
        loc.value = fieldContext.location ?? '';
        device.value = getOrCreateDeviceId();
    }

    function updateDashboardWeather() {
        const weatherEl = document.getElementById('dashboardWeatherValue');
        const sprayEl = document.getElementById('dashboardSprayValue');
        if (!weatherEl || !sprayEl) return;

        const temp = fieldContext.temperature_c;
        const humidity = fieldContext.humidity_pct;
        const rain = fieldContext.precipitation_mm;
        const hasLocation = Boolean(fieldContext.location || (fieldContext.lat !== null && fieldContext.lon !== null));
        if (temp === null && humidity === null && rain === null) {
            weatherEl.textContent = hasLocation ? (fieldContext.location || 'Current location') : 'Detect location to load weather';
            sprayEl.textContent = 'Pending';
            return;
        }
        weatherEl.textContent = `${temp !== null ? `${Number(temp).toFixed(1)} C` : '--'} | H ${humidity !== null ? `${Number(humidity).toFixed(0)}%` : '--'}`;
        const sprayScore = (temp !== null && temp >= 18 && temp <= 32 ? 1 : 0) + (humidity !== null && humidity <= 75 ? 1 : 0) + (rain !== null && rain < 1.5 ? 1 : 0);
        sprayEl.textContent = sprayScore >= 3 ? 'Optimal' : sprayScore === 2 ? 'Moderate' : 'Unfavorable';
    }

    function initCropChips() {
        document.querySelectorAll('.crop-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                document.querySelectorAll('.crop-chip').forEach(c => c.classList.remove('active'));
                chip.classList.add('active');
                const crop = chip.dataset.crop || 'Tomato';
                const fertCrop = document.getElementById('fertCropSelect');
                if (fertCrop) fertCrop.value = crop.toLowerCase();
            });
        });
    }

    function calcFertilizer() {
        const crop = document.getElementById('fertCropSelect')?.value || 'tomato';
        const count = Number(document.getElementById('fertTreeCount')?.value || 0);
        const out = document.getElementById('fertilizerResult');
        if (!out || count <= 0) return;
        const presets = {
            tomato: { n: 20, p: 10, k: 25 },
            potato: { n: 18, p: 12, k: 20 },
            maize: { n: 22, p: 8, k: 16 },
            apple: { n: 24, p: 7, k: 36 }
        };
        const p = presets[crop] || presets.tomato;
        out.innerHTML = `<strong>N:</strong> ${p.n * count} g | <strong>P:</strong> ${p.p * count} g | <strong>K:</strong> ${p.k * count} g<br><span class="muted">For ${count} plants (${crop}).</span>`;
    }

    function calcPesticide() {
        const area = Number(document.getElementById('pestAreaInput')?.value || 0);
        const dose = Number(document.getElementById('pestDoseInput')?.value || 0);
        const pump = Number(document.getElementById('pestPumpInput')?.value || 1);
        const water = Number(document.getElementById('pestWaterInput')?.value || 0);
        const out = document.getElementById('pesticideResult');
        if (!out || area <= 0 || dose <= 0 || pump <= 0 || water <= 0) return;
        const totalProduct = area * dose;
        const totalWater = area * water;
        const refills = Math.ceil(totalWater / pump);
        const productPerRefill = totalProduct / refills;
        out.innerHTML = `<strong>Total product:</strong> ${totalProduct.toFixed(1)} ml<br><strong>Total water:</strong> ${totalWater.toFixed(1)} L<br><strong>Pump refills:</strong> ${refills} (${productPerRefill.toFixed(1)} ml/refill)`;
    }

    function calcFarming() {
        const expense = Number(document.getElementById('farmExpenseInput')?.value || 0);
        const yieldKg = Number(document.getElementById('farmYieldInput')?.value || 0);
        const price = Number(document.getElementById('farmPriceInput')?.value || 0);
        const out = document.getElementById('farmingResult');
        if (!out || yieldKg <= 0 || price <= 0) return;
        const revenue = yieldKg * price;
        const profit = revenue - expense;
        const noLoss = expense > 0 ? (expense / yieldKg) : 0;
        out.innerHTML = `<strong>Revenue:</strong> INR ${revenue.toFixed(0)}<br><strong>Estimated profit:</strong> INR ${profit.toFixed(0)}<br><strong>No-loss price:</strong> INR ${noLoss.toFixed(2)}/kg`;
    }

    function setFieldStatus(text, type = 'info') {
        const el = document.getElementById('fieldStatus');
        if (!el) return;
        el.textContent = text;
        el.className = `field-status ${type}`;
    }

    function renderStores(stores = []) {
        const list = document.getElementById('storesList');
        if (!list) return;

        if (!stores.length) {
            const mapsSearchUrl = fieldContext.lat !== null && fieldContext.lon !== null
                ? `https://www.google.com/maps/search/crop+care+store/@${fieldContext.lat},${fieldContext.lon},13z`
                : null;
            list.innerHTML = mapsSearchUrl
                ? `<p class="muted">No nearby store data found right now.</p><a class="store-link" target="_blank" rel="noopener noreferrer" href="${mapsSearchUrl}"><i class="fas fa-map-marker-alt"></i> Search stores on map</a>`
                : '<p class="muted">No nearby store data found right now. Try again in a minute.</p>';
            return;
        }

        list.innerHTML = stores.map(store => `
            <article class="store-item">
                <div class="store-title">${store.name}</div>
                <div class="store-meta">${store.type} - ${store.distance_km} km away</div>
                <a class="store-link" target="_blank" rel="noopener noreferrer" href="${store.maps_url}">
                    <i class="fas fa-route"></i> Navigate
                </a>
            </article>
        `).join('');
    }

    function renderHotspot(hotspot) {
        const label = document.getElementById('hotspotLabel');
        const panel = document.getElementById('hotspotPanel');
        if (!label || !panel) return;
        if (!hotspot) {
            label.textContent = 'Unknown';
            panel.textContent = 'No local alert data yet.';
            return;
        }
        label.textContent = hotspot.level;
        const top = (hotspot.top_diseases || []).map(d => `${d.name} (${d.count})`).join(', ') || 'No dominant disease trend';
        panel.innerHTML = `
            <strong>${hotspot.message}</strong><br>
            Nearby cases (7d): ${hotspot.nearby_cases}, High severity: ${hotspot.high_severity_cases}<br>
            Top diseases: ${top}
        `;
    }

    function formatLocalTime(iso) {
        if (!iso) return 'Unknown time';
        const d = new Date(iso);
        if (Number.isNaN(d.getTime())) return 'Unknown time';
        return d.toLocaleString();
    }

    function renderSeverityBars(counts) {
        const root = document.getElementById('severityBars');
        if (!root) return;
        const total = Object.values(counts || {}).reduce((a, b) => a + b, 0) || 1;
        const rows = ['High', 'Moderate', 'Low', 'None'].map(level => {
            const value = counts?.[level] || 0;
            const pct = Math.round((value / total) * 100);
            return `
                <div class="severity-row">
                    <span class="severity-name">${level}</span>
                    <div class="severity-track"><div class="severity-fill severity-${level.toLowerCase()}" style="width:${pct}%"></div></div>
                    <span class="severity-count">${value}</span>
                </div>
            `;
        }).join('');
        root.innerHTML = rows;
    }

    function renderTopDiseases(items = []) {
        const root = document.getElementById('topDiseasesList');
        if (!root) return;
        if (!items.length) {
            root.innerHTML = '<p class="muted">No history yet.</p>';
            return;
        }
        root.innerHTML = items.map(item => `
            <div class="disease-item">
                <span>${item.name}</span>
                <strong>${item.count}</strong>
            </div>
        `).join('');
    }

    function renderRecentScans(items = []) {
        const root = document.getElementById('recentScansList');
        if (!root) return;
        if (!items.length) {
            root.innerHTML = '<p class="muted">No recent scans yet.</p>';
            return;
        }
        root.innerHTML = items.map(item => `
            <div class="scan-item">
                <div class="scan-top">
                    <strong>${item.disease || 'Unknown'}</strong>
                    <span class="scan-severity ${String(item.severity || 'None').toLowerCase()}">${item.severity || 'None'}</span>
                </div>
                <div class="scan-meta">
                    ${formatLocalTime(item.timestamp)} • confidence ${(Number(item.confidence || 0) * 100).toFixed(0)}%
                </div>
            </div>
        `).join('');
    }

    async function loadHistoryDashboard() {
        const deviceId = getOrCreateDeviceId();
        const rangeEl = document.getElementById('historyRangeSelect');
        const withinDays = Number(rangeEl?.value || 30);
        const adminToken = getAdminToken();
        try {
            const res = await fetch('/api/history-summary', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    device_id: deviceId,
                    within_days: withinDays,
                    admin_token: adminToken
                })
            });
            if (!res.ok) throw new Error('History fetch failed');
            const data = await res.json();
            const summary = data.summary || {};

            document.getElementById('histTotalScans').textContent = summary.total_scans ?? 0;
            document.getElementById('histScans7d').textContent = summary.last_7_days ?? 0;
            document.getElementById('histRepeatAlert').textContent = summary.repeat_alert?.disease ?
                `${summary.repeat_alert.disease} (${summary.repeat_alert.count_14_days})` : 'None';

            renderSeverityBars(summary.severity_counts || {});
            renderTopDiseases(summary.top_diseases || []);
            renderRecentScans(summary.recent_scans || []);
        } catch (err) {
            console.error(err);
        }
    }

    async function exportHistory(kind = 'csv') {
        const deviceId = getOrCreateDeviceId();
        const rangeEl = document.getElementById('historyRangeSelect');
        const withinDays = Number(rangeEl?.value || 30);
        const adminToken = getAdminToken();
        const endpoint = kind === 'pdf' ? '/api/history-export/pdf' : '/api/history-export/csv';
        try {
            const res = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    device_id: deviceId,
                    within_days: withinDays,
                    admin_token: adminToken
                })
            });
            if (!res.ok) throw new Error('Export failed');
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `plantai_history_${withinDays}d.${kind}`;
            a.click();
            URL.revokeObjectURL(url);
        } catch (err) {
            console.error(err);
        }
    }

    async function createHistoryShareLink(kind = 'csv') {
        const deviceId = getOrCreateDeviceId();
        const rangeEl = document.getElementById('historyRangeSelect');
        const withinDays = Number(rangeEl?.value || 30);
        const adminToken = getAdminToken();
        const res = await fetch('/api/history-share', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                device_id: deviceId,
                within_days: withinDays,
                kind,
                admin_token: adminToken
            })
        });
        if (!res.ok) throw new Error('Share link generation failed');
        const data = await res.json();
        const tokenParam = adminToken ? `?token=${encodeURIComponent(adminToken)}` : '';
        return `${window.location.origin}${data.share_path}${tokenParam}`;
    }

    async function shareHistory(kind = 'csv') {
        try {
            const link = await createHistoryShareLink(kind);
            const input = document.getElementById('historyShareLink');
            if (input) input.value = link;
        } catch (err) {
            console.error(err);
        }
    }

    async function copyShareLink() {
        const input = document.getElementById('historyShareLink');
        if (!input || !input.value) return;
        try {
            await navigator.clipboard.writeText(input.value);
        } catch (err) {
            input.select();
            document.execCommand('copy');
        }
    }

    function showShareQr() {
        const input = document.getElementById('historyShareLink');
        const wrap = document.getElementById('shareQrWrap');
        const img = document.getElementById('shareQrImage');
        if (!input || !wrap || !img || !input.value) return;
        const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=240x240&data=${encodeURIComponent(input.value)}`;
        img.src = qrUrl;
        wrap.style.display = 'flex';
    }

    function shareOnWhatsapp() {
        const input = document.getElementById('historyShareLink');
        if (!input || !input.value) return;
        const message = `PlantAI crop history report link: ${input.value}`;
        const waUrl = `https://wa.me/?text=${encodeURIComponent(message)}`;
        window.open(waUrl, '_blank', 'noopener,noreferrer');
    }

    const shareCenterModal = document.getElementById('shareCenterModal');
    const shareCenterLink = document.getElementById('shareCenterLink');
    const shareCenterKind = document.getElementById('shareKindSelect');
    const autoShareModeToggle = document.getElementById('autoShareModeToggle');

    function openShareCenter() {
        if (shareCenterModal) shareCenterModal.style.display = 'flex';
    }

    function closeShareCenter() {
        if (shareCenterModal) shareCenterModal.style.display = 'none';
    }

    async function generateShareCenterLink() {
        const kind = shareCenterKind?.value || 'csv';
        try {
            const link = await createHistoryShareLink(kind);
            if (shareCenterLink) shareCenterLink.value = link;
        } catch (err) {
            console.error(err);
        }
    }

    async function copyShareCenterLink() {
        if (!shareCenterLink || !shareCenterLink.value) return;
        try {
            await navigator.clipboard.writeText(shareCenterLink.value);
        } catch (err) {
            shareCenterLink.select();
            document.execCommand('copy');
        }
    }

    function showShareCenterQr() {
        const wrap = document.getElementById('shareCenterQrWrap');
        const img = document.getElementById('shareCenterQrImage');
        if (!shareCenterLink || !shareCenterLink.value || !wrap || !img) return;
        img.src = `https://api.qrserver.com/v1/create-qr-code/?size=240x240&data=${encodeURIComponent(shareCenterLink.value)}`;
        wrap.style.display = 'flex';
    }

    async function shareCenterTo(channel) {
        let link = shareCenterLink?.value || '';
        const autoMode = autoShareModeToggle?.checked ?? true;
        if (autoMode || !link) {
            try {
                const kind = shareCenterKind?.value || 'csv';
                link = await createHistoryShareLink(kind);
                if (shareCenterLink) shareCenterLink.value = link;
            } catch (err) {
                console.error(err);
                return;
            }
        }
        if (!link) return;
        const text = `PlantAI crop history report: ${link}`;
        let url = '';
        if (channel === 'whatsapp') url = `https://wa.me/?text=${encodeURIComponent(text)}`;
        if (channel === 'telegram') url = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${encodeURIComponent('PlantAI crop history report')}`;
        if (channel === 'email') url = `mailto:?subject=${encodeURIComponent('PlantAI Crop History Report')}&body=${encodeURIComponent(text)}`;
        if (channel === 'sms') url = `sms:?&body=${encodeURIComponent(text)}`;
        if (url) window.open(url, '_blank', 'noopener,noreferrer');
    }

    shareCenterModal?.addEventListener('click', (e) => {
        if (e.target === shareCenterModal) closeShareCenter();
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && shareCenterModal?.style.display === 'flex') {
            closeShareCenter();
        }
    });

    function updateRiskBadge(impactText) {
        const el = document.getElementById('riskLabel');
        if (!el) return;
        if (!impactText) {
            el.textContent = 'Unknown';
            return;
        }
        el.textContent = impactText;
    }

    async function loadFieldInsights(lat, lon) {
        setFieldStatus('Loading weather and nearby store insights...', 'info');
        try {
            const res = await fetch('/api/field-insights', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    lat,
                    lon
                })
            });
            if (!res.ok) throw new Error('Unable to fetch field insights');
            const data = await res.json();

            fieldContext.location = data.location || 'Current location';
            fieldContext.temperature_c = data.weather?.temperature_c ?? null;
            fieldContext.humidity_pct = data.weather?.humidity_pct ?? null;
            fieldContext.precipitation_mm = data.weather?.precipitation_mm ?? null;
            fieldContext.stores = data.stores || [];
            fieldContext.risk_reason = data.environment?.risk_reason || null;
            fieldContext.hotspot = data.hotspot || null;

            document.getElementById('locationLabel').textContent = fieldContext.location;
            document.getElementById('tempLabel').textContent = fieldContext.temperature_c !== null ?
                `${Number(fieldContext.temperature_c).toFixed(1)} C` : 'Unavailable';
            document.getElementById('humidityLabel').textContent = fieldContext.humidity_pct !== null ?
                `${Number(fieldContext.humidity_pct).toFixed(0)}%` : 'Unavailable';
            document.getElementById('precipitationLabel').textContent = fieldContext.precipitation_mm !== null ?
                `${Number(fieldContext.precipitation_mm).toFixed(1)} mm` : 'Unavailable';
            updateRiskBadge(fieldContext.risk_reason || 'Pending');
            renderStores(fieldContext.stores);
            renderHotspot(fieldContext.hotspot);
            updateDashboardWeather();
            syncHiddenLocationInputs();
            const hasWeather = fieldContext.temperature_c !== null || fieldContext.humidity_pct !== null || fieldContext.precipitation_mm !== null;
            if (hasWeather || fieldContext.stores.length) {
                setFieldStatus('Field intelligence loaded successfully.', 'success');
            } else {
                setFieldStatus('Location detected. Live weather/store providers are unavailable right now.', 'info');
            }
        } catch (err) {
            console.error(err);
            setFieldStatus('Unable to load weather/store data. You can still run detection.', 'error');
            renderStores([]);
            renderHotspot(null);
            updateDashboardWeather();
        }
    }

    function requestLocationInsights() {
        if (!navigator.geolocation) {
            setFieldStatus('Geolocation is not supported by this browser.', 'error');
            return;
        }

        setFieldStatus('Requesting location access...', 'info');
        navigator.geolocation.getCurrentPosition(
            position => {
                fieldContext.lat = Number(position.coords.latitude.toFixed(6));
                fieldContext.lon = Number(position.coords.longitude.toFixed(6));
                syncHiddenLocationInputs();
                loadFieldInsights(fieldContext.lat, fieldContext.lon);
            },
            error => {
                console.error(error);
                setFieldStatus('Location access denied. Enable location for weather/store features.', 'error');
            }, {
                enableHighAccuracy: true,
                timeout: 10000
            }
        );
    }

    const navbarToggle = document.querySelector('.navbar-toggle');
    const navbarMenu = document.querySelector('.navbar-menu');
    const navViewLinks = Array.from(document.querySelectorAll('.nav-link[data-view]'));
    const mobileDockButtons = Array.from(document.querySelectorAll('.dock-item[data-view]'));
    const viewPanels = Array.from(document.querySelectorAll('[data-view-panel]'));

    function setActiveView(view) {
        const availableViews = new Set(viewPanels.map(panel => panel.dataset.viewPanel));
        const nextView = availableViews.has(view) ? view : 'detection';

        viewPanels.forEach(panel => {
            const isVisible = panel.dataset.viewPanel === nextView;
            panel.classList.toggle('is-hidden', !isVisible);
            if (isVisible) {
                panel.classList.remove('panel-enter');
                requestAnimationFrame(() => panel.classList.add('panel-enter'));
            }
        });

        navViewLinks.forEach(link => {
            link.classList.toggle('active', link.dataset.view === nextView);
        });
        mobileDockButtons.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.view === nextView);
        });

        document.body.classList.toggle('non-detection-view', nextView !== 'detection');

        if (navbarMenu) {
            navbarMenu.classList.remove('active');
        }
    }

    if (navbarToggle) {
        navbarToggle.addEventListener('click', function() {
            navbarMenu.classList.toggle('active');
        });
    }

    navViewLinks.forEach(link => {
        link.addEventListener('click', (event) => {
            event.preventDefault();
            const targetView = link.dataset.view || 'detection';
            setActiveView(targetView);
            const targetHash = link.getAttribute('href') || '#detection';
            window.history.replaceState(null, '', targetHash);
        });
    });

        mobileDockButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const targetView = btn.dataset.view || 'detection';
                setActiveView(targetView);
                const map = {
                    detection: '#detection',
                    features: '#features',
                    tools: '#tools',
                    field: '#field-intel',
                    history: '#history-dashboard',
                    literature: '#literature'
                };
                window.history.replaceState(null, '', map[targetView] || '#detection');
            });
        });

    const hashToView = {
        '#detection': 'detection',
        '#features': 'features',
        '#tools': 'tools',
        '#field-intel': 'field',
        '#history-dashboard': 'history',
        '#literature': 'literature'
    };
    setActiveView(hashToView[window.location.hash] || 'detection');

    document.querySelectorAll('.method-tab').forEach(tab => {
        tab.addEventListener('click', function() {
            const method = this.dataset.method;

            document.querySelectorAll('.method-tab').forEach(t => t.classList.remove('active'));
            this.classList.add('active');

            document.querySelectorAll('.detection-tab').forEach(t => t.classList.remove('active'));
            document.getElementById(method).classList.add('active');

            if (method === 'webcam') {
                initWebcam();
            } else if (method === 'live') {
                initLiveDetection();
            }
        });
    });

    const fileInput = document.getElementById('fileInput');
    const preview = document.getElementById('preview');
    const previewContainer = document.getElementById('preview-container');
    const fileLabel = document.querySelector('.file-label');

    if (fileInput) {
        fileInput.addEventListener('change', () => {
            const file = fileInput.files[0];
            if (file) {
                preview.src = URL.createObjectURL(file);
                previewContainer.style.display = 'block';
            }
        });
    }

    if (fileLabel) {
        fileLabel.addEventListener('dragover', (e) => {
            e.preventDefault();
            fileLabel.classList.add('dragover');
        });
        fileLabel.addEventListener('dragleave', () => {
            fileLabel.classList.remove('dragover');
        });
        fileLabel.addEventListener('drop', (e) => {
            e.preventDefault();
            fileLabel.classList.remove('dragover');
            fileInput.files = e.dataTransfer.files;
            const event = new Event('change', {
                bubbles: true
            });
            fileInput.dispatchEvent(event);
        });
    }

    document.getElementById('detectLocationBtn')?.addEventListener('click', requestLocationInsights);
    document.getElementById('refreshHistoryBtn')?.addEventListener('click', loadHistoryDashboard);
    document.getElementById('historyRangeSelect')?.addEventListener('change', loadHistoryDashboard);
    document.getElementById('exportHistoryCsvBtn')?.addEventListener('click', () => exportHistory('csv'));
    document.getElementById('exportHistoryPdfBtn')?.addEventListener('click', () => exportHistory('pdf'));
    document.getElementById('shareHistoryCsvBtn')?.addEventListener('click', () => shareHistory('csv'));
    document.getElementById('shareHistoryPdfBtn')?.addEventListener('click', () => shareHistory('pdf'));
    document.getElementById('copyShareLinkBtn')?.addEventListener('click', copyShareLink);
    document.getElementById('showShareQrBtn')?.addEventListener('click', showShareQr);
    document.getElementById('shareWhatsappBtn')?.addEventListener('click', shareOnWhatsapp);
    document.getElementById('openShareCenterBtn')?.addEventListener('click', openShareCenter);
    document.getElementById('closeShareCenterBtn')?.addEventListener('click', closeShareCenter);
    document.getElementById('generateShareCenterLinkBtn')?.addEventListener('click', generateShareCenterLink);
    document.getElementById('shareCenterCopyBtn')?.addEventListener('click', copyShareCenterLink);
    document.getElementById('shareCenterQrBtn')?.addEventListener('click', showShareCenterQr);
    document.getElementById('shareCenterWhatsappBtn')?.addEventListener('click', () => shareCenterTo('whatsapp'));
    document.getElementById('shareCenterTelegramBtn')?.addEventListener('click', () => shareCenterTo('telegram'));
    document.getElementById('shareCenterEmailBtn')?.addEventListener('click', () => shareCenterTo('email'));
    document.getElementById('shareCenterSmsBtn')?.addEventListener('click', () => shareCenterTo('sms'));
    document.getElementById('calcFertilizerBtn')?.addEventListener('click', calcFertilizer);
    document.getElementById('calcPesticideBtn')?.addEventListener('click', calcPesticide);
    document.getElementById('calcFarmingBtn')?.addEventListener('click', calcFarming);
    document.getElementById('dashboardCaptureBtn')?.addEventListener('click', () => {
        setActiveView('detection');
        document.querySelectorAll('.method-tab').forEach(t => t.classList.remove('active'));
        document.querySelector('.method-tab[data-method="upload"]')?.classList.add('active');
        document.querySelectorAll('.detection-tab').forEach(t => t.classList.remove('active'));
        document.getElementById('upload')?.classList.add('active');
        document.getElementById('detection')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    initCropChips();
    updateDashboardWeather();
    calcFertilizer();
    calcPesticide();
    calcFarming();

    let webcamStream = null;

    function initWebcam() {
        const video = document.getElementById('webcamVideo');
        if (!video) return;

        if (webcamStream) {
            video.srcObject = webcamStream;
            return;
        }

        showStatus('webcam-status', 'Requesting webcam access...', 'info');

        navigator.mediaDevices.getUserMedia({
            video: {
                width: {
                    ideal: 1280
                },
                height: {
                    ideal: 720
                },
                facingMode: 'user'
            },
            audio: false
        }).then(stream => {
            webcamStream = stream;
            video.srcObject = stream;
            showStatus('webcam-status', '✓ Webcam ready', 'success');
        }).catch(err => {
            console.error('Webcam error:', err);
            showStatus('webcam-status', '✗ Unable to access webcam. Please check permissions.', 'error');
        });
    }

    document.getElementById('captureBtn')?.addEventListener('click', captureImage);

    function captureImage() {
        const video = document.getElementById('webcamVideo');
        const canvas = document.getElementById('webcamCanvas');

        if (!video.srcObject) {
            showStatus('webcam-status', '✗ Webcam not initialized', 'error');
            return;
        }

        try {
            const ctx = canvas.getContext('2d');
            canvas.width = video.videoWidth || 640;
            canvas.height = video.videoHeight || 480;

            ctx.drawImage(video, 0, 0);
            showStatus('webcam-status', 'Processing image...', 'info');

            canvas.toBlob(blob => {
                if (!blob) {
                    showStatus('webcam-status', '✗ Failed to capture image', 'error');
                    return;
                }

                const formData = new FormData();
                formData.append('file', blob, 'capture.jpg');
                formData.append('user_lat', fieldContext.lat ?? '');
                formData.append('user_lon', fieldContext.lon ?? '');
                formData.append('user_temp', fieldContext.temperature_c ?? '');
                formData.append('user_humidity', fieldContext.humidity_pct ?? '');
                formData.append('user_precipitation', fieldContext.precipitation_mm ?? '');
                formData.append('user_location', fieldContext.location ?? '');
                formData.append('device_id', getOrCreateDeviceId());

                fetch('/predict', {
                    method: 'POST',
                    body: formData
                }).then(response => response.text())
                    .then(html => {
                        document.open();
                        document.write(html);
                        document.close();
                    })
                    .catch(err => {
                        console.error('Prediction error:', err);
                        showStatus('webcam-status', `✗ Prediction failed: ${err.message}`, 'error');
                    });
            }, 'image/jpeg', 0.95);
        } catch (err) {
            console.error('Capture error:', err);
            showStatus('webcam-status', `✗ Capture failed: ${err.message}`, 'error');
        }
    }

    let liveStream = null;
    let detectionInterval = null;

    function initLiveDetection() {
        const video = document.getElementById('liveVideo');
        if (!video) return;

        if (liveStream) {
            video.srcObject = liveStream;
            return;
        }

        showStatus('live-status', 'Requesting webcam access...', 'info');

        navigator.mediaDevices.getUserMedia({
            video: {
                width: {
                    ideal: 1280
                },
                height: {
                    ideal: 720
                },
                facingMode: 'user'
            },
            audio: false
        }).then(stream => {
            liveStream = stream;
            video.srcObject = stream;
            showStatus('live-status', '✓ Webcam ready - Click Start Detection', 'success');
        }).catch(err => {
            console.error('Live webcam error:', err);
            showStatus('live-status', '✗ Unable to access webcam. Please check permissions.', 'error');
        });
    }

    document.getElementById('startBtn')?.addEventListener('click', startDetection);
    document.getElementById('stopBtn')?.addEventListener('click', startDetection);

    function startDetection() {
        const video = document.getElementById('liveVideo');
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');

        if (!video.srcObject) {
            showStatus('live-status', '✗ Webcam not initialized', 'error');
            return;
        }

        if (detectionInterval) {
            clearInterval(detectionInterval);
            detectionInterval = null;
            startBtn.style.display = 'block';
            stopBtn.style.display = 'none';
            showStatus('live-status', 'Detection stopped', 'info');
            return;
        }

        startBtn.style.display = 'none';
        stopBtn.style.display = 'block';
        showStatus('live-status', '🔴 Live detection running...', 'success');

        detectionInterval = setInterval(() => {
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');

            canvas.width = video.videoWidth || 640;
            canvas.height = video.videoHeight || 480;
            ctx.drawImage(video, 0, 0);

            canvas.toBlob(blob => {
                if (!blob) return;

                const formData = new FormData();
                formData.append('file', blob, 'frame.jpg');

                fetch('/detect_video', {
                    method: 'POST',
                    body: formData
                }).then(res => {
                    if (!res.ok) throw new Error('Detection failed');
                    return res.blob();
                }).then(imageBlob => {
                    const output = document.getElementById('liveOutput');
                    output.src = URL.createObjectURL(imageBlob);
                    output.style.display = 'block';
                }).catch(err => {
                    console.error('Detection error:', err);
                });
            }, 'image/jpeg', 0.85);
        }, 1000);
    }

    const chatToggle = document.getElementById('chatToggle');
    const chatWidget = document.getElementById('chatWidget');
    const chatClose = document.getElementById('chatClose');
    const chatForm = document.getElementById('chatForm');
    const chatMessages = document.getElementById('chatMessages');
    const chatInput = document.getElementById('chatInput');
    const chatLangSelect = document.getElementById('chatLangSelect');

    const currentDiagnosis = {
        disease: bootstrap.diagnosis?.disease || 'Unknown',
        severity: bootstrap.diagnosis?.severity || 'None',
        confidence: Number(bootstrap.diagnosis?.confidence || 0),
        risk_note: bootstrap.diagnosis?.risk_note || ''
    };

    function addChatMessage(role, text) {
        const node = document.createElement('div');
        node.className = `chat-msg ${role}`;
        node.textContent = text;
        chatMessages.appendChild(node);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    chatToggle?.addEventListener('click', () => {
        chatWidget.classList.toggle('open');
    });

    chatClose?.addEventListener('click', () => {
        chatWidget.classList.remove('open');
    });

    chatForm?.addEventListener('submit', async(e) => {
        e.preventDefault();
        const message = chatInput.value.trim();
        if (!message) return;

        addChatMessage('user', message);
        chatInput.value = '';

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    message,
                    disease: currentDiagnosis.disease,
                    severity: currentDiagnosis.severity,
                    confidence: currentDiagnosis.confidence,
                    temperature_c: fieldContext.temperature_c,
                    humidity_pct: fieldContext.humidity_pct,
                    precipitation_mm: fieldContext.precipitation_mm,
                    risk_note: currentDiagnosis.risk_note || fieldContext.risk_reason,
                    lang: chatLangSelect?.value || 'en'
                })
            });
            if (!res.ok) throw new Error('Chat service unavailable');
            const data = await res.json();
            addChatMessage('bot', data.answer || 'I could not generate a response for that question.');
        } catch (err) {
            console.error(err);
            addChatMessage('bot', 'Live chat is temporarily unavailable. Please try again.');
        }
    });

    let currentPlan = [];

    function renderPlan(plan = []) {
        const planList = document.getElementById('planList');
        const downloadBtn = document.getElementById('downloadPlanBtn');
        if (!planList) return;

        if (!plan.length) {
            planList.innerHTML = '<p class="muted">No plan generated yet.</p>';
            if (downloadBtn) downloadBtn.style.display = 'none';
            return;
        }

        planList.innerHTML = plan.map(step => `
            <div class="plan-item">
                <strong>${step.day}</strong>
                <p>${step.task}</p>
            </div>
        `).join('');
        if (downloadBtn) downloadBtn.style.display = 'inline-flex';
    }

    async function generateTreatmentPlan() {
        if (currentDiagnosis.disease === 'Unknown') return;
        try {
            const res = await fetch('/api/treatment-plan', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    disease: currentDiagnosis.disease,
                    severity: currentDiagnosis.severity,
                    risk_note: currentDiagnosis.risk_note || fieldContext.risk_reason
                })
            });
            if (!res.ok) throw new Error('Plan generation failed');
            const data = await res.json();
            currentPlan = data.plan || [];
            renderPlan(currentPlan);
        } catch (err) {
            console.error(err);
            renderPlan([]);
        }
    }

    function downloadPlan() {
        if (!currentPlan.length) return;
        const content = currentPlan.map(s => `${s.day}: ${s.task}`).join('\n');
        const blob = new Blob([content], {
            type: 'text/plain;charset=utf-8'
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `treatment_plan_${currentDiagnosis.disease.replace(/\s+/g, '_')}.txt`;
        a.click();
        URL.revokeObjectURL(url);
    }

    document.getElementById('generatePlanBtn')?.addEventListener('click', generateTreatmentPlan);
    document.getElementById('downloadPlanBtn')?.addEventListener('click', downloadPlan);

    if (document.getElementById('generatePlanBtn') && currentDiagnosis.disease !== 'Unknown') {
        generateTreatmentPlan();
    }
    bindAuthUi();
    syncHiddenLocationInputs();
    loadHistoryDashboard();
})();
