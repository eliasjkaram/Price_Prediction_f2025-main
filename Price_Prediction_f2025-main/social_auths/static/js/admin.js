('use strict');
function getCookie(name) {
    var cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            // Check if the cookie name matches the desired name
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
  }

function redirectToAnotherPage(page) {
    window.location.href = page;
  }

  $(document).ready(function(){
    $('#admin-signin').on('click', function() {
        var formData = new FormData();
        const selectname = document.querySelector('#email-input').value;
        const selectpwd = document.querySelector('#pwd-input').value;
        console.log("-->", selectname, selectpwd);

        formData.append('username', selectname);
        formData.append('pwd', selectpwd)

        $.ajax({
            url: '',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                console.log("login?-->", response.is_login)
                if (response.is_login) {
                    redirectToAnotherPage("admin_dashboard");
                }
            }
        });
    })

    
});