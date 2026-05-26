/**
 * SysAgenda — JavaScript Principal
 * Utilitários globais, máscaras de input e helpers
 */

// ── CSRF Token Helper ────────────────────────────────────────────
function getCsrfToken() {
  return document.querySelector('meta[name="csrf-token"]')?.content || '';
}

// ── Fetch com CSRF ───────────────────────────────────────────────
function fetchPost(url, data = {}) {
  return fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCsrfToken(),
    },
    body: JSON.stringify(data),
  });
}

// ── Formatação de Moeda ──────────────────────────────────────────
function formatarMoeda(val) {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(val || 0);
}

// ── Máscara CPF ──────────────────────────────────────────────────
function mascaraCpf(v) {
  v = v.replace(/\D/g, '');
  v = v.replace(/(\d{3})(\d)/, '$1.$2');
  v = v.replace(/(\d{3})(\d)/, '$1.$2');
  v = v.replace(/(\d{3})(\d{1,2})$/, '$1-$2');
  return v;
}

// ── Máscara Telefone ─────────────────────────────────────────────
function mascaraTelefone(v) {
  v = v.replace(/\D/g, '');
  if (v.length <= 10) {
    v = v.replace(/(\d{2})(\d{4})(\d{0,4})/, '($1) $2-$3');
  } else {
    v = v.replace(/(\d{2})(\d{5})(\d{0,4})/, '($1) $2-$3');
  }
  return v;
}

// ── Máscara CEP ──────────────────────────────────────────────────
function mascaraCep(v) {
  v = v.replace(/\D/g, '');
  v = v.replace(/(\d{5})(\d)/, '$1-$2');
  return v;
}

// ── Aplicar máscaras nos inputs ──────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // CPF
  document.querySelectorAll('input[name="cpf"]').forEach(el => {
    el.addEventListener('input', () => { el.value = mascaraCpf(el.value); });
  });

  // Telefone
  document.querySelectorAll('input[name="telefone"]').forEach(el => {
    el.addEventListener('input', () => { el.value = mascaraTelefone(el.value); });
  });

  // CEP
  document.querySelectorAll('input[name="cep"]').forEach(el => {
    el.addEventListener('input', () => { el.value = mascaraCep(el.value); });
    el.addEventListener('blur', () => {
      const cep = el.value.replace(/\D/g, '');
      if (cep.length === 8) buscarCep(cep, el);
    });
  });

  // Auto-dismiss alerts após 5s
  document.querySelectorAll('.alert.alert-dismissible').forEach(el => {
    setTimeout(() => {
      bootstrap.Alert.getOrCreateInstance(el)?.close();
    }, 5000);
  });

  // Tooltips Bootstrap
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
    new bootstrap.Tooltip(el);
  });
});

// ── Buscar CEP via ViaCEP ────────────────────────────────────────
function buscarCep(cep, inputEl) {
  fetch(`https://viacep.com.br/ws/${cep}/json/`)
    .then(r => r.json())
    .then(d => {
      if (d.erro) return;
      const form = inputEl.closest('form');
      if (!form) return;
      const set = (name, val) => {
        const el = form.querySelector(`[name="${name}"]`);
        if (el && !el.value) el.value = val;
      };
      set('logradouro', d.logradouro || '');
      set('bairro', d.bairro || '');
      set('cidade', d.localidade || '');
      set('estado', d.uf || '');
    })
    .catch(() => {});
}

// ── Copiar para clipboard ────────────────────────────────────────
function copiarTexto(texto, btn) {
  navigator.clipboard.writeText(texto).then(() => {
    if (btn) {
      const orig = btn.innerHTML;
      btn.innerHTML = '<i class="bi bi-check"></i> Copiado!';
      setTimeout(() => { btn.innerHTML = orig; }, 2500);
    }
  });
}

// ── Confirmação de exclusão ──────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', e => {
      if (!confirm(el.dataset.confirm || 'Confirmar esta ação?')) {
        e.preventDefault();
        e.stopPropagation();
      }
    });
  });
});

// ── Toggle de Visibilidade de Senha ─────────────────────────────
function toggleSenha(inputId, iconId) {
  const input = document.getElementById(inputId);
  const icon = document.getElementById(iconId);
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    if (icon) { icon.classList.remove('bi-eye'); icon.classList.add('bi-eye-slash'); }
  } else {
    input.type = 'password';
    if (icon) { icon.classList.remove('bi-eye-slash'); icon.classList.add('bi-eye'); }
  }
}

// ── Navbar scroll effect ────────────────────────────────────────
(function() {
  const nav = document.querySelector('.navbar-sa');
  if (!nav) return;
  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) {
      requestAnimationFrame(() => {
        nav.classList.toggle('scrolled', window.scrollY > 40);
        ticking = false;
      });
      ticking = true;
    }
  });
})();
