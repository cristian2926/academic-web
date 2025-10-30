// Funciones JavaScript para interactividad

// Actualizar nota en tiempo real
function actualizarNota(estudianteId, cursoId, elemento) {
    const nota = elemento.value;
    
    if (nota === '' || (nota >= 0 && nota <= 20)) {
        // Mostrar loading
        const button = elemento.nextElementSibling;
        const originalHtml = button.innerHTML;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        button.disabled = true;
        
        fetch('/docente/actualizar_nota', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                estudiante_id: estudianteId,
                curso_id: cursoId,
                nota: nota
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                mostrarMensaje('Nota actualizada exitosamente', 'success');
                elemento.classList.remove('is-invalid');
                elemento.classList.add('is-valid');
                
                // Actualizar visualmente la tabla
                const row = elemento.closest('tr');
                const badgeCell = row.querySelector('td:nth-child(3)');
                if (nota === '') {
                    badgeCell.innerHTML = '<span class="badge bg-secondary">Sin calificar</span>';
                } else {
                    const badgeClass = nota >= 13 ? 'bg-success' : 'bg-warning';
                    badgeCell.innerHTML = `<span class="badge ${badgeClass} fs-6">${nota}</span>`;
                }
            } else {
                mostrarMensaje(data.message, 'error');
                elemento.classList.add('is-invalid');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            mostrarMensaje('Error al actualizar la nota', 'error');
        })
        .finally(() => {
            // Restaurar botón
            button.innerHTML = originalHtml;
            button.disabled = false;
        });
    } else {
        elemento.classList.add('is-invalid');
        mostrarMensaje('La nota debe estar entre 0 y 20', 'error');
    }
}

// Mostrar mensajes temporales
function mostrarMensaje(mensaje, tipo) {
    const alertClass = tipo === 'error' ? 'alert-danger' : 'alert-success';
    const icon = tipo === 'error' ? 'fa-exclamation-triangle' : 'fa-check-circle';
    
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert ${alertClass} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        <i class="fas ${icon} me-2"></i>${mensaje}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    container.insertBefore(alertDiv, container.firstChild);
    
    // Auto-eliminar después de 5 segundos
    setTimeout(() => {
        if (alertDiv.parentElement) {
            alertDiv.remove();
        }
    }, 5000);
}

// Confirmar antes de acciones importantes
function confirmarAccion(mensaje) {
    return confirm(mensaje);
}

// Validación de formularios
function validarFormulario(formId) {
    const form = document.getElementById(formId);
    const inputs = form.querySelectorAll('input[required], select[required], textarea[required]');
    let isValid = true;

    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid');
            isValid = false;
        } else {
            input.classList.remove('is-invalid');
        }
    });

    return isValid;
}

// Inicializar tooltips de Bootstrap
document.addEventListener('DOMContentLoaded', function() {
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Validación de contraseñas coincidentes
    const password = document.getElementById('password');
    const confirmPassword = document.getElementById('confirm_password');
    
    if (password && confirmPassword) {
        function validatePassword() {
            if (password.value !== confirmPassword.value) {
                confirmPassword.classList.add('is-invalid');
            } else {
                confirmPassword.classList.remove('is-invalid');
            }
        }
        
        password.addEventListener('input', validatePassword);
        confirmPassword.addEventListener('input', validatePassword);
    }
});