('use strict');

console.log('layout.js loaded')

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

function displayMarketDB(cols, DB, selector) {
    // console.log("stock_db length: ", DB[0].length)
    // console.log("stock_cols length: ", cols)
    var tables = `
    <thead class="thead-dark">
        <tr>
            ${cols.map(key => `<th>${key}</th>`)}
        </tr>
    </thead><tbody>
    `;
    // console.log("dblength: ", DB[0].length)
    for (var i = 0; i < DB.length; i++) {
        // console.log(DB[0][i], "<--")
        tables += `<tr>`
        for (var j = 0; j < DB[0].length; j++) {
            
            tables += `
                <td>${DB[i][j]}</td>
            `
        }
        tables += `</tr>`
    }
    tables += `</tbody>`
    $(selector).html(tables)
}

$(document).ready(function(){
    
    $('#uoa-tb').on('click', function() {
        var formData = new FormData();
        formData.append('tb-name', 'uoa-tb')
        console.log("displaying")
        $.ajax({
            url: '/',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                console.log("success");
                let {db, field} = response;
                db = JSON.parse(response.db.replace(/NaN/g, '\"\"'));
                // his_db = JSON.parse(response.his_db)
                // mas_db = JSON.parse(response.mas_db)
                field = JSON.parse(response.field.replace(/NaN/g, '\"\"'));
                console.log("success", db);
                displayMarketDB(field, db, "#market-table");
            }
        });
    })

    $('#his-tb').on('click', function() {
        var formData = new FormData();
        formData.append('tb-name', 'his-tb')
        console.log("displaying")
        $.ajax({
            url: '/',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                console.log("success");
                let {db, field} = response;
                // uoa_db = JSON.parse(response.uoa_db)
                db = JSON.parse(response.db.replace(/NaN/g, '\"\"'));
                // mas_db = JSON.parse(response.mas_db)
                field = JSON.parse(response.field.replace(/NaN/g, '\"\"'));
                console.log("success", db);
                displayMarketDB(field, db, "#market-table");
            }
        });
    })

    $('#mas-tb').on('click', function() {
        var formData = new FormData();
        formData.append('tb-name', 'mas-tb')
        console.log("displaying")
        $.ajax({
            url: '/',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                console.log("success");
                let {db, field} = response;
                // uoa_db = JSON.parse(response.uoa_db)
                // his_db = JSON.parse(response.his_db)
                db = JSON.parse(response.db.replace(/NaN/g, '\"\"'));
                field = JSON.parse(response.field.replace(/NaN/g, '\"\"'));
                console.log("success", db);
                displayMarketDB(field, db, "#market-table");
            }
        });
    })
});