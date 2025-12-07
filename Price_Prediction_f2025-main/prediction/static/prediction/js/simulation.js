('use strict');
console.log('simulation.js loaded')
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

function displayDailyDB(cols, DB, selector) {
    console.log("stock_db length: ", DB.length)
    console.log("stock_cols: ", cols)
    var tables = `
    <table class="table table-striped">
    <thead class="thead-dark">
        <tr>
            ${cols.map(key => `<th>${key}</th>`)}
        </tr>
    </thead><tbody>
    `;
    console.log("sample: ", DB[0][1])
    for (var i = 0; i < DB.length; i++) {
        console.log(DB[0].length, "<--")
        tables += `<tr>`
        for (var j = 0; j < DB[0].length; j++) {
            
            tables += `
                <td contenteditable="false">${DB[i][j]}</td>
            `
        }
        tables += `</tr>`
    }
    tables += `
    </tbody>
    </table>
    `
    console.log(tables)
    $(selector).html(tables)
}

$(document).ready(function () {
    $("#simulate-view").on('click', function () {
        var formData = new FormData();
        const selectdate = document.querySelector('#simul-dates').value;

        formData.append('sim_d', selectdate);
        $.ajax({
            url: '/simulator',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function (response) {
                sim_res = response.sim_res
                headers = response.headers
                console.log("res: ", sim_res)
                console.log("heads: ", headers)
                // $('#imshow').html(img_tag)

                displayDailyDB(headers, sim_res, '.simulation_table')

            }
        });
    })
});