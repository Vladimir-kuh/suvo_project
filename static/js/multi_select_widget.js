function initializeMultiSelectWidget(widget, hiddenSelect) {
    const searchInput = widget.querySelector('.msw-search');
    const optionsContainer = widget.querySelector('.msw-options');
    const selectedContainer = widget.querySelector('.msw-selected-pills');
    const selectAllBtn = widget.querySelector('.msw-select-all');
    const clearAllBtn = widget.querySelector('.msw-clear-all');
    const countDisplay = widget.querySelector('.msw-count');

    let allOptions = Array.from(optionsContainer.querySelectorAll('.msw-option'));

    function updateCount() {
        const selectedCount = Array.from(hiddenSelect.options).filter(o => o.selected).length;
        countDisplay.textContent = `Выбрано: ${selectedCount}`;
    }

    function renderPills() {
        selectedContainer.innerHTML = '';
        Array.from(hiddenSelect.options).forEach(option => {
            if (option.selected) {
                const pill = document.createElement('div');
                pill.className = 'msw-pill';
                pill.textContent = option.text;
                const removeBtn = document.createElement('span');
                removeBtn.textContent = '×';
                removeBtn.onclick = (e) => {
                    e.stopPropagation();
                    option.selected = false;
                    optionsContainer.querySelector(`[data-value="${option.value}"]`).classList.remove('selected');
                    renderPills();
                    updateCount();
                };
                pill.appendChild(removeBtn);
                selectedContainer.appendChild(pill);
            }
        });
    }

    allOptions.forEach(div => {
        div.addEventListener('click', () => {
            const option = hiddenSelect.querySelector(`option[value="${div.dataset.value}"]`);
            option.selected = !option.selected;
            div.classList.toggle('selected');
            renderPills();
            updateCount();
        });
    });

    searchInput.addEventListener('input', () => {
        const filter = searchInput.value.toLowerCase();
        allOptions.forEach(div => {
            const text = div.textContent.toLowerCase();
            div.style.display = text.includes(filter) ? '' : 'none';
        });
    });

    selectAllBtn.addEventListener('click', () => {
        allOptions.forEach(div => {
            if (div.style.display !== 'none') {
                hiddenSelect.querySelector(`option[value="${div.dataset.value}"]`).selected = true;
                div.classList.add('selected');
            }
        });
        renderPills();
        updateCount();
    });

    clearAllBtn.addEventListener('click', () => {
        Array.from(hiddenSelect.options).forEach(o => o.selected = false);
        allOptions.forEach(div => div.classList.remove('selected'));
        renderPills();
        updateCount();
    });

    // Initial render
    renderPills();
    updateCount();
}