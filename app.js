const API = {
    get: async (url) => {
        const res = await fetch(url);
        if (!res.ok) throw new Error(await res.text());
        return res.json();
    },
    post: async (url, data) => {
        const res = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(await res.text());
        return res.json();
    }
};

const CATEGORY_ICONS = {
    '家政': '🧹',
    '美食': '🍜',
    '健康': '💆',
    '教育': '📚'
};

const STATUS_CLASSES = {
    '待确认': 'status-pending',
    '已接单': 'status-accepted',
    '服务中': 'status-servicing',
    '已完成': 'status-completed',
    '已评价': 'status-reviewed',
    '已取消': 'status-cancelled'
};

const SERVICE_DURATION = {
    "保洁": 120,
    "搬家": 240,
    "修缮": 180,
    "家电维修": 120,
    "外卖": 60,
    "食材配送": 60,
    "按摩": 90,
    "理发上门": 60,
    "医疗咨询": 30,
    "家教": 120,
    "才艺课": 90
};

let categories = {};
let selectedTimeSlot = null;
let selectedRating = 0;

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type}`;
    setTimeout(() => toast.classList.add('hidden'), 3000);
}

function showModal(content) {
    document.getElementById('modal-body').innerHTML = content;
    document.getElementById('modal').classList.remove('hidden');
}

function closeModal() {
    document.getElementById('modal').classList.add('hidden');
    selectedTimeSlot = null;
    selectedRating = 0;
}

function formatPrice(fen) {
    return (fen / 100).toFixed(2);
}

function calculateEndTime(startTimeStr, serviceType) {
    const duration = SERVICE_DURATION[serviceType] || 60;
    const [h, m] = startTimeStr.split(':').map(Number);
    const totalMinutes = h * 60 + m + duration;
    const endH = Math.floor(totalMinutes / 60);
    const endM = totalMinutes % 60;
    return `${endH.toString().padStart(2, '0')}:${endM.toString().padStart(2, '0')}`;
}

function navigateTo(pageName) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.getElementById(`page-${pageName}`).classList.add('active');
    const btn = document.querySelector(`[data-page="${pageName}"]`);
    if (btn) btn.classList.add('active');

    if (pageName === 'holidays') {
        loadHolidays();
    }
}

async function initCategories() {
    categories = await API.get('/api/categories');
    
    const categorySelect = document.getElementById('category-select');
    const registerCategory = document.getElementById('register-category');
    const compareCategory = document.getElementById('compare-category');
    
    Object.keys(categories).forEach(cat => {
        categorySelect.innerHTML += `<option value="${cat}">${cat}</option>`;
        registerCategory.innerHTML += `<option value="${cat}">${cat}</option>`;
        compareCategory.innerHTML += `<option value="${cat}">${cat}</option>`;
    });
    
    const categoryGrid = document.getElementById('category-grid');
    categoryGrid.innerHTML = Object.entries(categories).map(([cat, services]) => `
        <div class="category-card" data-category="${cat}">
            <div class="category-icon">${CATEGORY_ICONS[cat] || '🏷️'}</div>
            <h4>${cat}</h4>
            <p>${services.join(' · ')}</p>
        </div>
    `).join('');
    
    categoryGrid.querySelectorAll('.category-card').forEach(card => {
        card.addEventListener('click', () => {
            document.getElementById('category-select').value = card.dataset.category;
            updateServiceTypes(card.dataset.category);
            navigateTo('categories');
            loadProviders();
        });
    });
}

function updateServiceTypes(category, targetId = 'service-type-select') {
    const select = document.getElementById(targetId);
    select.innerHTML = '<option value="">全部服务</option>';
    if (categories[category]) {
        categories[category].forEach(st => {
            select.innerHTML += `<option value="${st}">${st}</option>`;
        });
    }
}

function renderProviderCard(provider) {
    return `
        <div class="provider-card">
            <div class="provider-header">
                <div>
                    <div class="provider-name">${provider.name}</div>
                    <div class="provider-meta">${provider.category} · ${provider.service_type}</div>
                </div>
                <div class="provider-rating">⭐ ${provider.avg_rating} (${provider.review_count})</div>
            </div>
            <div class="provider-meta">📍 ${provider.city} ${provider.district}</div>
            <div class="provider-meta">🕐 ${provider.work_hours}</div>
            <div class="provider-tags">
                <span class="tag">💵 基础价</span>
                ${provider.holiday_markup > 0 ? `<span class="tag holiday">节假日+${provider.holiday_markup}%</span>` : ''}
            </div>
            <div class="provider-price">¥${formatPrice(provider.price)} <small>/次</small></div>
            <button class="btn-primary" onclick="openBookingModal('${provider.id}')">立即预约</button>
        </div>
    `;
}

async function loadProviders() {
    const category = document.getElementById('category-select').value;
    const serviceType = document.getElementById('service-type-select').value;
    const city = document.getElementById('search-city').value;
    const district = document.getElementById('search-district').value;
    
    let url = '/api/providers?';
    if (category) url += `category=${encodeURIComponent(category)}&`;
    if (serviceType) url += `service_type=${encodeURIComponent(serviceType)}&`;
    if (city) url += `city=${encodeURIComponent(city)}&`;
    if (district) url += `district=${encodeURIComponent(district)}&`;
    
    const providers = await API.get(url);
    const container = document.getElementById('providers-list');
    
    if (providers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">🔍</div>
                <p>暂无符合条件的服务商</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = providers.map(renderProviderCard).join('');
}

async function loadNearbyProviders() {
    const city = document.getElementById('filter-city').value;
    const district = document.getElementById('filter-district').value;
    
    let url = '/api/providers?';
    if (city) url += `city=${encodeURIComponent(city)}&`;
    if (district) url += `district=${encodeURIComponent(district)}&`;
    
    const providers = await API.get(url);
    const container = document.getElementById('nearby-providers');
    
    if (providers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📍</div>
                <p>该区域暂无服务商，试试其他城市吧</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = providers.slice(0, 6).map(renderProviderCard).join('');
}

async function openBookingModal(providerId) {
    const provider = await API.get(`/api/provider/${providerId}`);
    const today = new Date().toISOString().split('T')[0];
    
    showModal(`
        <h3>预约服务 - ${provider.name}</h3>
        <div class="provider-meta">${provider.category} · ${provider.service_type}</div>
        <div class="provider-meta">📍 ${provider.city} ${provider.district}</div>
        <div class="provider-meta">⏱️ 服务时长约 ${SERVICE_DURATION[provider.service_type] || 60} 分钟</div>
        <div class="provider-price" style="margin: 15px 0;">¥${formatPrice(provider.price)} <small>/次</small></div>
        
        <div class="form-group">
            <label>您的姓名 *</label>
            <input type="text" id="booking-user-name" required>
        </div>
        <div class="form-group">
            <label>联系电话 *</label>
            <input type="tel" id="booking-user-phone" required>
        </div>
        <div class="form-group">
            <label>服务地址 *</label>
            <input type="text" id="booking-address" required>
        </div>
        <div class="form-group">
            <label>服务日期 *</label>
            <input type="date" id="booking-date" min="${today}" value="${today}">
        </div>
        <div id="time-slots-container"></div>
        <div id="price-preview"></div>
        
        <button class="btn-primary" onclick="submitBooking('${providerId}')">确认下单</button>
    `);
    
    document.getElementById('booking-date').addEventListener('change', () => loadTimeSlots(providerId));
    loadTimeSlots(providerId);
}

async function loadTimeSlots(providerId) {
    const date = document.getElementById('booking-date').value;
    if (!date) return;
    
    const data = await API.post('/api/check-availability', { provider_id: providerId, date });
    const provider = await API.get(`/api/provider/${providerId}`);
    
    const container = document.getElementById('time-slots-container');
    
    let html = '<label>选择开始时间 *</label><div class="time-slots">';
    data.available.forEach(t => {
        const endTime = calculateEndTime(t, provider.service_type);
        html += `<span class="time-slot" data-time="${t}">${t}<br><small>至${endTime}</small></span>`;
    });
    data.booked.forEach(t => {
        const endTime = calculateEndTime(t, provider.service_type);
        html += `<span class="time-slot disabled">${t}<br><small>至${endTime}</small></span>`;
    });
    html += '</div>';
    container.innerHTML = html;
    
    container.querySelectorAll('.time-slot:not(.disabled)').forEach(slot => {
        slot.addEventListener('click', () => {
            container.querySelectorAll('.time-slot').forEach(s => s.classList.remove('selected'));
            slot.classList.add('selected');
            selectedTimeSlot = slot.dataset.time;
            updatePricePreview(providerId, date, selectedTimeSlot);
        });
    });
    
    updatePricePreview(providerId, date, null);
}

async function updatePricePreview(providerId, date, time) {
    const provider = await API.get(`/api/provider/${providerId}`);
    const holiday = await API.get(`/api/holiday/${date}`);
    const preview = document.getElementById('price-preview');
    
    const isHoliday = holiday && holiday.surcharge_rate > 0;
    let finalPrice = provider.price;
    let surcharge = 0;
    let surchargeRate = 0;
    
    if (isHoliday) {
        const providerMarkup = provider.holiday_markup || 0;
        surchargeRate = Math.max(holiday.surcharge_rate, providerMarkup);
        surcharge = Math.round(provider.price * surchargeRate / 100);
        finalPrice = provider.price + surcharge;
    }
    
    let html = '';
    if (isHoliday) {
        html += `<div class="holiday-banner">🎉 ${date} 是${holiday.name}，将收取 ${surchargeRate}% 服务费</div>`;
    }
    
    html += `
        <div class="price-breakdown">
            <div><span>基础价格</span><span>¥${formatPrice(provider.price)}</span></div>
            ${isHoliday ? `<div><span>节假日加价 (${surchargeRate}%)</span><span>+¥${formatPrice(surcharge)}</span></div>` : ''}
            <div class="total"><span>预计总价</span><span>¥${formatPrice(finalPrice)}</span></div>
        </div>
    `;
    
    preview.innerHTML = html;
}

async function submitBooking(providerId) {
    const userName = document.getElementById('booking-user-name').value;
    const userPhone = document.getElementById('booking-user-phone').value;
    const address = document.getElementById('booking-address').value;
    const date = document.getElementById('booking-date').value;
    
    if (!userName || !userPhone || !address || !date || !selectedTimeSlot) {
        showToast('请填写完整信息并选择时间', 'error');
        return;
    }
    
    try {
        const result = await API.post('/api/order/create', {
            provider_id: providerId,
            user_name: userName,
            user_phone: userPhone,
            service_date: date,
            start_time: selectedTimeSlot,
            address: address
        });
        
        showToast(`下单成功！订单号: ${result.id}`);
        closeModal();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function loadOrders() {
    const userName = document.getElementById('order-user-name').value;
    if (!userName) {
        showToast('请输入姓名查询订单', 'error');
        return;
    }
    
    const orders = await API.get(`/api/orders?user=${encodeURIComponent(userName)}`);
    const container = document.getElementById('orders-list');
    
    if (orders.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📋</div>
                <p>暂无订单记录</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = orders.map(order => `
        <div class="order-card">
            <div class="order-header">
                <div>
                    <strong>${order.provider_name}</strong>
                    <div class="order-id">订单号: ${order.id}</div>
                </div>
                <span class="order-status ${STATUS_CLASSES[order.status]}">${order.status}</span>
            </div>
            <div class="order-info">
                <div><strong>服务:</strong> ${order.service_type}</div>
                <div><strong>金额:</strong> ¥${formatPrice(order.final_price)}</div>
                <div><strong>时间:</strong> ${order.service_date} ${order.start_time}-${order.end_time}</div>
                <div><strong>地址:</strong> ${order.address}</div>
                ${order.is_holiday ? `<div><strong>节假日:</strong> +¥${formatPrice(order.holiday_surcharge)}</div>` : ''}
            </div>
            <div class="order-actions">
                ${order.status === '待确认' ? `<button class="btn-danger" onclick="updateOrderStatus('${order.id}', '已取消')">取消订单</button>` : ''}
                ${order.status === '待确认' ? `<button class="btn-success" onclick="updateOrderStatus('${order.id}', '已接单')">确认接单</button>` : ''}
                ${order.status === '已接单' ? `<button class="btn-primary" onclick="updateOrderStatus('${order.id}', '服务中')">开始服务</button>` : ''}
                ${order.status === '服务中' ? `<button class="btn-success" onclick="updateOrderStatus('${order.id}', '已完成')">完成服务</button>` : ''}
                ${order.status === '已完成' ? `<button class="btn-primary" onclick="openReviewModal('${order.id}', '${order.provider_id}')">去评价</button>` : ''}
            </div>
        </div>
    `).join('');
}

async function updateOrderStatus(orderId, status) {
    try {
        await API.post(`/api/order/${orderId}/status`, { status });
        showToast(`订单状态已更新为: ${status}`);
        loadOrders();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

function openReviewModal(orderId, providerId) {
    showModal(`
        <h3>评价服务</h3>
        <div class="form-group">
            <label>评分</label>
            <div class="star-rating">
                ${[1,2,3,4,5].map(i => `<span class="star" data-rating="${i}">★</span>`).join('')}
            </div>
        </div>
        <div class="form-group">
            <label>评价内容 *</label>
            <textarea id="review-content" rows="4" placeholder="请分享您的服务体验..." required></textarea>
        </div>
        <button class="btn-primary" onclick="submitReview('${orderId}', '${providerId}')">提交评价</button>
    `);
    
    document.querySelectorAll('.star').forEach(star => {
        star.addEventListener('click', () => {
            selectedRating = parseInt(star.dataset.rating);
            document.querySelectorAll('.star').forEach((s, i) => {
                s.classList.toggle('active', i < selectedRating);
            });
        });
    });
}

async function submitReview(orderId, providerId) {
    const content = document.getElementById('review-content').value;
    
    if (selectedRating === 0 || !content) {
        showToast('请选择评分并填写评价内容', 'error');
        return;
    }
    
    try {
        const result = await API.post('/api/review/submit', {
            order_id: orderId,
            provider_id: providerId,
            rating: selectedRating,
            content: content
        });
        showToast(`评价成功！服务商新评分: ${result.new_rating} ⭐`);
        closeModal();
        loadOrders();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function loadPriceCompare() {
    const category = document.getElementById('compare-category').value;
    const serviceType = document.getElementById('compare-service-type').value;
    
    if (!category || !serviceType) {
        showToast('请选择服务分类和类型', 'error');
        return;
    }
    
    const providers = await API.get(`/api/providers?category=${encodeURIComponent(category)}&service_type=${encodeURIComponent(serviceType)}&sort=price`);
    const container = document.getElementById('compare-results');
    
    if (providers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">💰</div>
                <p>暂无该类型的服务商</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = `
        <div class="price-compare-table">
            <table>
                <thead>
                    <tr>
                        <th>排名</th>
                        <th>服务商</th>
                        <th>区域</th>
                        <th>评分</th>
                        <th>价格</th>
                        <th>节假日加价</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody>
                    ${providers.map((p, i) => `
                        <tr>
                            <td>${i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : i + 1}</td>
                            <td><strong>${p.name}</strong></td>
                            <td>${p.city} ${p.district}</td>
                            <td>⭐ ${p.avg_rating} (${p.review_count})</td>
                            <td class="price-highlight">¥${formatPrice(p.price)}</td>
                            <td>${p.holiday_markup > 0 ? `+${p.holiday_markup}%` : '-'}</td>
                            <td><button class="btn-secondary" onclick="openBookingModal('${p.id}')">预约</button></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

async function loadHolidays() {
    const holidays = await API.get('/api/holidays');
    const container = document.getElementById('holidays-list');
    
    if (holidays.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📅</div>
                <p>暂无节假日配置</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = `
        <div class="price-compare-table">
            <table>
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>节假日名称</th>
                        <th>加价比例</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody>
                    ${holidays.map(h => `
                        <tr>
                            <td>${h.date}</td>
                            <td>${h.name}</td>
                            <td>+${h.surcharge_rate}%</td>
                            <td>
                                <button class="btn-secondary" onclick="editHoliday('${h.date}', '${h.name}', ${h.surcharge_rate})">编辑</button>
                                <button class="btn-danger" onclick="deleteHoliday('${h.date}')">删除</button>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

function editHoliday(date, name, surchargeRate) {
    showModal(`
        <h3>编辑节假日</h3>
        <div class="form-group">
            <label>日期</label>
            <input type="text" id="edit-holiday-date" value="${date}" readonly>
        </div>
        <div class="form-group">
            <label>节假日名称 *</label>
            <input type="text" id="edit-holiday-name" value="${name}" required>
        </div>
        <div class="form-group">
            <label>加价比例（%）*</label>
            <input type="number" id="edit-holiday-rate" min="0" max="100" value="${surchargeRate}" required>
        </div>
        <button class="btn-primary" onclick="saveHolidayEdit()">保存</button>
    `);
}

async function saveHolidayEdit() {
    const date = document.getElementById('edit-holiday-date').value;
    const name = document.getElementById('edit-holiday-name').value;
    const rate = document.getElementById('edit-holiday-rate').value;
    
    if (!name || rate === '') {
        showToast('请填写完整信息', 'error');
        return;
    }
    
    try {
        await API.post('/api/holiday/update', { date, name, surcharge_rate: parseInt(rate) });
        showToast('更新成功');
        closeModal();
        loadHolidays();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function deleteHoliday(date) {
    if (!confirm(`确定要删除节假日 ${date} 吗？`)) return;
    
    try {
        await API.post('/api/holiday/delete', { date });
        showToast('删除成功');
        loadHolidays();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function initProviderForm() {
    const registerCategory = document.getElementById('register-category');
    registerCategory.addEventListener('change', () => {
        const select = document.getElementById('register-service-type');
        select.innerHTML = '<option value="">请选择</option>';
        if (categories[registerCategory.value]) {
            categories[registerCategory.value].forEach(st => {
                select.innerHTML += `<option value="${st}">${st}</option>`;
            });
        }
    });
    
    document.getElementById('provider-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData.entries());
        
        try {
            const result = await API.post('/api/provider/register', data);
            showToast(`入驻成功！服务商ID: ${result.id}`);
            e.target.reset();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

async function initHolidayForm() {
    document.getElementById('holiday-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData.entries());
        
        try {
            await API.post('/api/holiday/create', {
                date: data.date,
                name: data.name,
                surcharge_rate: parseInt(data.surcharge_rate)
            });
            showToast('添加成功');
            e.target.reset();
            loadHolidays();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => navigateTo(btn.dataset.page));
    });
    
    document.querySelector('.close-btn').addEventListener('click', closeModal);
    document.getElementById('modal').addEventListener('click', (e) => {
        if (e.target.id === 'modal') closeModal();
    });
    
    document.getElementById('btn-search').addEventListener('click', loadProviders);
    document.getElementById('btn-filter-nearby').addEventListener('click', loadNearbyProviders);
    document.getElementById('btn-search-orders').addEventListener('click', loadOrders);
    document.getElementById('btn-compare').addEventListener('click', loadPriceCompare);
    
    document.getElementById('category-select').addEventListener('change', (e) => {
        updateServiceTypes(e.target.value);
    });
    
    document.getElementById('compare-category').addEventListener('change', (e) => {
        const select = document.getElementById('compare-service-type');
        select.innerHTML = '<option value="">选择服务</option>';
        if (categories[e.target.value]) {
            categories[e.target.value].forEach(st => {
                select.innerHTML += `<option value="${st}">${st}</option>`;
            });
        }
    });
    
    await initCategories();
    await initProviderForm();
    await initHolidayForm();
    await loadNearbyProviders();
});
