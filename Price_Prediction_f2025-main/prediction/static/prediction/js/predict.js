('use strict');
console.log('predict.js loaded')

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
    console.log("stock_cols length: ", cols)
    var tables = `
    <thead>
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
    tables += `</tbody>`
    $(selector).html(tables)
}

function w3_open() {
    document.getElementById("mySidebar").style.display = "block";
}
function w3_close() {
    document.getElementById("mySidebar").style.display = "none";
}

$(document).ready(function(){
    const loading_button = document.getElementsByClassName('file-uploader__submit-button')[0];
    // loading_button.addEventListener('click', loadingOverlay);

    function loadingOverlay() {
        const loadingOverlay = document.getElementById('loading-overlay');
        const content = document.getElementById('content');

        loadingOverlay.style.display = "flex";
    }

    // $('#updater').on('click', function() {
    //     var formData = new FormData();
    //     console.log("Performing Updater")
    //     $.ajax({
    //         url: '/daily-updater',
    //         type: 'POST',
    //         data: formData,
    //         processData: false,
    //         headers: {
    //             'X-CSRFToken': getCookie('csrftoken')
    //         },
    //         contentType: false,
    //         success: function(response){
    //             let {stock_cols,stock_DB,option_cols,option_DB} = response
    //             stock_cols = JSON.parse(response.stock_fields)
    //             stock_DB = JSON.parse(stock_DB.replace(/NaN/g, '\"\"'))
    //             option_cols = JSON.parse(response.option_fields)
    //             option_DB = JSON.parse(option_DB.replace(/NaN/g, '\"\"'))

    //             console.log(option_cols.length, "--")
    //             displayDailyDB(stock_cols, stock_DB, "#stocks")
    //             displayDailyDB(option_cols, option_DB, "#options")
    //         },
    //         error: function (xhr, status, error) {
    //             console.log("error", status, error)
    //           }
    //     });
    // })

    $('#predict').on('click', function() {
        var formData = new FormData();
        console.log("Predicting now . . .")

        const loadingOverlay = document.getElementById('loading-overlay');
        loadingOverlay.style.display = "flex";

        $.ajax({
            url: '/Predicter',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                
                $("#downloader").attr('href', `/download-predict/${response.id}`)
                let {pred_cols, pred_DB, top_cols, top_DB, bot_cols, bot_DB} = response
                pred_cols = JSON.parse(response.predf_fields)
                pred_DB = JSON.parse(response.predf_DB)
                top_cols = JSON.parse(response.top_fields)
                top_DB = JSON.parse(response.top_DB)
                bot_cols = JSON.parse(response.bot_fields)
                bot_DB = JSON.parse(response.bot_DB)
                displayDailyDB(pred_cols, pred_DB, "#predictres")
                displayDailyDB(top_cols, top_DB, "#top")
                displayDailyDB(bot_cols, bot_DB, "#bottom")
                loadingOverlay.style.display = "none";

            }
        });
    })
    
    // $('#downloader').on('click', function() {
    //     var formData = new FormData();
    //     console.log("downloading csv file . . .")
    //     $.ajax({
    //         url: '/downloader',
    //         type: 'POST',
    //         data: formData,
    //         processData: false,
    //         headers: {
    //             'X-CSRFToken': getCookie('csrftoken')
    //         },
    //         contentType: false,
    //         success: function(response){
    //             let {pred_cols, pred_DB, top_cols, top_DB, bot_cols, bot_DB} = response
    //             pred_cols = JSON.parse(response.predf_fields)
    //             pred_DB = JSON.parse(response.predf_DB)
    //             top_cols = JSON.parse(response.top_fields)
    //             top_DB = JSON.parse(response.top_DB)
    //             bot_cols = JSON.parse(response.bot_fields)
    //             bot_DB = JSON.parse(response.bot_DB)
    //             displayDailyDB(pred_cols, pred_DB, "#predictres")
    //             displayDailyDB(top_cols, top_DB, "#top")
    //             displayDailyDB(bot_cols, bot_DB, "#bottom")
    //         }
    //     });
    //     // fetch('/Predicter')

    // })

    
    
});