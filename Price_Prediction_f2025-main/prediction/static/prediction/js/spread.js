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
    for (var i = 0; i < DB[0].length; i++) {
        // console.log(DB[0][i], "<--")
        tables += `<tr>`
        for (var j = 0; j < DB.length; j++) {
            
            tables += `
                <td contenteditable="false">${DB[j][i]}</td>
            `
        }
        tables += `</tr>`
    }
    tables += `</tbody></table>`
    $(selector).html(tables)
}

function createTable() {
    var index = 100;

    var tableElement = document.getElementsByClassName("table_tbody")[0];
    tableElement.innerHTML = '';

    console.log(currentIndex)



    if (currentIndex == 1) {
        prev.disabled = true;
    } else if (currentIndex == Math.ceil(Object.keys(data).length / index)) {
        next.disabled = true;
    } else {
        prev.disabled = false;
        next.disabled = false;
    }

    for (var i = currentIndex * index - index; i <= currentIndex * index - 1; i++) {
        const html = `   
            <tr>
                <td>${i}</td>
                <td>${data[i].Spread}</td>
                <td>${data[i].Side}</td>
                <td>${data[i].Qty}</td>
                <td>${data[i].Symbol}</td>
                <td>${data[i].Exp}</td>
                <td>${data[i].Strike}</td>
                <td>${data[i].Type}</td>
                <td>${data[i].Mark}</td>
                <td>${data[i].ProbOfProfit}</td>
                <td>${data[i].MaxP}</td>
            </tr>
            `;
        tableElement.innerHTML += html;
    }

}

$(document).ready(function(){
    $('#spread_view').on('click', function() {
        var formData = new FormData();
        // console.log($('#select_list')[0].)
        // formData.append('db', $(document).getElementById('select_list').content);
        console.log("Getting spread now . . .")

        const loadingOverlay = document.getElementById('loading-overlay');
        loadingOverlay.style.display = "flex";

        const selectValue = document.querySelector('#select_list').value;
        const selectType = document.querySelector('#spread_type').value;
        console.log("type: ", selectType);

        formData.append('db', selectValue)
        formData.append('type', selectType)
        $.ajax({
            url: '/spread_view',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                let {spread_cols, spread_DB} = response
                spread_cols = JSON.parse(response.spread_cols)
                spread_DB = JSON.parse(response.spread_DB.replace(/NaN/g, '\"\"'))
                // spread_cols = response.spread_cols
                // spread_DB = response.spread_DB
                displayDailyDB(spread_cols, spread_DB, ".prediction_table")

                // const loadingOverlay = document.getElementById('loading-overlay');
                loadingOverlay.style.display = "none";
            }
        });
        // fetch('/Predicter')

    })
    
    const predict_button = document.getElementById('predict');

    // predict_button.addEventListener('click', function () {
    //     createTable();

    // });
});

const spread_loading =  document.getElementById('spread_view');

// spread_loading.addEventListener('click', loadingOverlay);

// function loadingOverlay() {
//     const loadingOverlay = document.getElementById('loading-overlay');
//     const content = document.getElementById('content');



//     console.log('----------------')

//     loadingOverlay.style.display = "flex";
// }