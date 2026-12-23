// ===== GLOBAL =====

let user = null;

// ===== PAGE CHANGE =====

function showReg() {
    pageLogin.classList.add('hidden');
    pageReg.classList.remove('hidden');
}

function showLogin() {
    pageReg.classList.add('hidden');
    pageLogin.classList.remove('hidden');
}

function showPage(p) {

    if (p == 'create') {
        viewCreate.classList.remove('hidden');
        viewDash.classList.add('hidden');
        tabCreate.classList.add('active');
        tabDash.classList.remove('active');
    } else {
        viewCreate.classList.add('hidden');
        viewDash.classList.remove('hidden');
        tabDash.classList.add('active');
        tabCreate.classList.remove('active');
        loadTickets();
        loadStats();
    }

}

// ===== LOGIN / REGISTER =====

async function register() {

    let r = await fetch('/api/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            name: rName.value,
            email: rEmail.value,
            password: rPass.value,
            role: rRole.value
        })
    });

    let d = await r.json();
    regMsg.innerText = d.message;

    if (r.ok) setTimeout(showLogin, 800);
}

async function login() {

    let r = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            email: lEmail.value,
            password: lPass.value
        })
    });

    let d = await r.json();

    if (!r.ok) {
        loginMsg.innerText = d.message;
        return;
    }

    user = d;
    pageLogin.classList.add('hidden');
    pageMain.classList.remove('hidden');
    topUser.innerHTML = `Hi, ${d.name} (${d.role})`;
    showPage('create');
}

function logout() {
    location.reload();
}

// ===== DASHBOARD =====

async function loadStats() {

    let r = await fetch('/api/stats');
    let s = await r.json();

    sTotal.innerText = s.total;
    sOpen.innerText = s.open;
    sProg.innerText = s.inprogress;
    sRes.innerText = s.resolved;
    sClosed.innerText = s.closed;
    sEsc.innerText = s.escalated;
}

async function loadTickets() {

    let r = await fetch(`/api/tickets?search=${searchBox.value}&status=${fStatus.value}&priority=${fPriority.value}`);
    let data = await r.json();

    list.innerHTML = data.map(t => `

        <tr>
            <td>#${t.id}</td>

            <td>
                <b>${t.title}</b><br>

                <small>
                    ${t.description || ''}<br>
                    Category: ${t.category} |
                    By: ${t.created_by} |
                    Deadline: ${t.deadline || '-'}
                </small>

                ${t.escalated ? '<br><b style="color:red">⚠️ ESCALATED</b>' : ''}
            </td>

            <td><span class="badge ${t.priority}">${t.priority}</span></td>

            <td>${t.team}<br><small>To: ${t.assigned_to}</small></td>

            <td>
                <select onchange="updateTicket(${t.id}, this.value, '${t.priority}', '${t.assigned_to}', '${t.team}', '${t.deadline}')">
                    <option ${t.status == 'Open' ? 'selected' : ''}>Open</option>
                    <option ${t.status == 'In Progress' ? 'selected' : ''}>In Progress</option>
                    <option ${t.status == 'Resolved' ? 'selected' : ''}>Resolved</option>
                    <option ${t.status == 'Closed' ? 'selected' : ''}>Closed</option>
                </select>
            </td>

            <td>
                <button class="btnSmall btnRed" onclick="delTicket(${t.id})">Delete</button>
                <br>
                <button class="btnSmall" onclick="viewLog(${t.id})">History</button>
            </td>
        </tr>

    `).join('') || '<tr><td colspan=6>No Tickets Found. Please Create a Ticket.</td></tr>';

}

// ===== TICKET ACTIONS =====

async function createTicket() {

    if (!title.value) {
        alert('Please enter a ticket title!');
        return;
    }

    await fetch('/api/tickets', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            title: title.value,
            category: category.value,
            priority: priority.value,
            description: desc.value,
            team: team.value,
            assigned_to: assigned.value,
            deadline: deadline.value,
            created_by: user ? user.name : 'Employee'
        })
    });

    alert('Ticket Created Successfully! Redirecting to Dashboard...');
    showPage('dash');
}

async function updateTicket(id, status, priority, assigned, team, deadline) {

    await fetch(`/api/tickets/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            status,
            priority,
            assigned_to: assigned,
            team,
            deadline,
            by_user: user.name
        })
    });

    loadTickets();
    loadStats();
}

async function delTicket(id) {

    if (confirm('Are you sure you want to delete this ticket?')) {
        await fetch(`/api/tickets/${id}`, { method: 'DELETE' });
        loadTickets();
        loadStats();
    }

}

async function viewLog(id) {

    let r = await fetch(`/api/logs/${id}`);
    let d = await r.json();

    alert(d.map(l => `${l.time} - ${l.action} by ${l.by_user}`).join('\n') || 'No History Found');

}