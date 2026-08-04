document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.media-upload-widget').forEach(initMediaUploadWidget);
});

function getCookie(name) {
    const match = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return match ? decodeURIComponent(match[2]) : null;
}

function initMediaUploadWidget(widget) {
    const kind = widget.dataset.kind;
    const uploadUrl = widget.dataset.uploadUrl;
    const textInput = widget.querySelector('input[type="text"]');
    const fileInput = widget.querySelector('.media-upload-file');
    const button = widget.querySelector('.media-upload-btn');
    const status = widget.querySelector('.media-upload-status');

    if (!fileInput || !textInput || !uploadUrl) {
        return;
    }

    if (button) {
        const size = textInput.offsetHeight;
        if (size) {
            button.style.width = size + 'px';
            button.style.height = size + 'px';
        }
    }

    fileInput.addEventListener('change', function () {
        const file = fileInput.files[0];
        if (!file) {
            return;
        }

        if (kind === 'sound') {
            const idiomField = document.getElementById('id_idiom');
            const posField = document.getElementById('id_pos');
            const idiomId = idiomField ? idiomField.value : '';
            const posId = posField ? posField.value : '';
            if (!idiomId || !posId) {
                setStatus(status, 'Сначала выберите язык/диалект и часть речи', true);
                fileInput.value = '';
                return;
            }
            uploadFile(file, { idiom_id: idiomId, pos_id: posId });
        } else {
            uploadFile(file, {});
        }
    });

    function uploadFile(file, extraFields) {
        const formData = new FormData();
        formData.append('file', file);
        Object.keys(extraFields).forEach(function (key) {
            formData.append(key, extraFields[key]);
        });

        setStatus(status, 'Загрузка...', false);

        fetch(uploadUrl, {
            method: 'POST',
            headers: { 'X-CSRFToken': getCookie('csrftoken') },
            body: formData,
        })
            .then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        throw new Error(data.error || 'Ошибка загрузки');
                    }
                    return data;
                });
            })
            .then(function (data) {
                textInput.value = data.filename;
                setStatus(status, data.message || ('Готово: ' + data.filename), false);
            })
            .catch(function (err) {
                setStatus(status, err.message, true);
            })
            .finally(function () {
                fileInput.value = '';
            });
    }
}

function setStatus(el, text, isError) {
    if (!el) {
        return;
    }
    el.textContent = text;
    el.classList.toggle('media-upload-error', !!isError);
}
