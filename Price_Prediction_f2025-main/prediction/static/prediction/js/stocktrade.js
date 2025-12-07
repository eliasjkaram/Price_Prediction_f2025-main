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
  
function detectActiveButton() {
    const activeButton = document.querySelector('.tradehistory-group.active');

    return activeButton.textContent
}

function historyTableDisplay(cols, data, selector) {
    var tables = `
    <table class="table table-striped table-bordered">
    <thead class="thead-dark">
        <tr>
            ${cols.map(key => `<th>${key}</th>`).join('')}
        </tr>
    </thead><tbody>
    `;
    if (data.length != 0){
        for (var i=0; i<data.length; i++) {
            tables += `<tr>`
            for (var j = 0; j < data[0].length; j++) {
                
                tables += `
                    <td contenteditable="false">${data[i][j]}</td>
                `
            }
            tables += `</tr>`
        }
        tables += `</tbody></table>`
    }
    
    $(selector).html(tables)
}

function myFunction() {
    document.getElementById("stockDropdown").classList.toggle("show");
}

function dropfun() {
    document.getElementById("setting-dropdown").classList.toggle("show");
}

function setActive(selectedButton) {
    const buttons = document.querySelectorAll('.tradehistory-group');
    buttons.forEach(button => {
        button.classList.remove('active');
    });
    selectedButton.classList.add('active');
}

function setValue(selectedStock) {
    document.getElementById('stock-dropbtn').textContent = selectedStock.textContent
    document.getElementById("stockDropdown").classList.toggle("show");
}

function setSide(selectedside) {
    document.getElementById('side-dropbtn').textContent = selectedside.textContent
    document.getElementById("sideDropdown").classList.toggle("show");
}

function dropfunction() {
    document.getElementById("sideDropdown").classList.toggle("show");
  }
  
function filterFunction() {
    const input = document.getElementById("myInput");
    const filter = input.value.toUpperCase();
    const div = document.getElementById("stockDropdown");
    const a = div.getElementsByTagName("a");
    for (let i = 0; i < a.length; i++) {
      txtValue = a[i].textContent || a[i].innerText;
      if (txtValue.toUpperCase().indexOf(filter) > -1) {
        a[i].style.display = "";
      } else {
        a[i].style.display = "none";
      }
    }
  }

function sidefilterFunction() {
    const input = document.getElementById("mysideInput");
    const filter = input.value.toUpperCase();
    const div = document.getElementById("side-drop");
    const a = div.getElementsByTagName("a");
    for (let i = 0; i < a.length; i++) {
      txtValue = a[i].textContent || a[i].innerText;
      if (txtValue.toUpperCase().indexOf(filter) > -1) {
        a[i].style.display = "";
      } else {
        a[i].style.display = "none";
      }
    }
}

$(document).ready(function(){
    $('.tradehistory-group').on('click', function() {
        const mode = detectActiveButton();
        const url = '/trading/stocks/'+mode

        var formData = new FormData();
        formData.append('working-mode', mode)
        $.ajax({
            url: url,
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                let {data, titles} = response
                console.log("his: ", titles)
                titles = JSON.parse(response.titles)
                data = JSON.parse(response.data)

                historyTableDisplay(titles, data, ".tradeview-table")
            }
        });
    })
    
    $('.model-confirm').on('click', function() {
        const radios = document.querySelectorAll('input[name="model-name"]');
        var selectedlabel = '';
        radios.forEach(radio => {
            if (radio.checked) {
                const label = document.querySelector(`label[for="${radio.id}"]`);
                selectedlabel = label.textContent
            }
        });
        console.log(selectedlabel)
        document.getElementById('modelselect-btn').textContent = selectedlabel;

    })

    $('.st-simulator').on('click', function() {
        stock_name = document.getElementById('stock-dropbtn').textContent;
        model_name = document.getElementById('modelselect-btn').textContent;

        var formData = new FormData();
        formData.append('stock', stock_name);
        formData.append('model', model_name);
        $.ajax({
            url: '/trading/stocks/price_estimate',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                let {symbol, current_price, predicted_price, model_name, input_window, output_window, loss} = response;
                
                symbol          = JSON.parse(response.symbol)
                current_price   = JSON.parse(response.current_price)
                predicted_price = JSON.parse(response.predicted_price)
                model_name      = JSON.parse(JSON.stringify(response.model_name))
                input_window    = JSON.parse(response.input_window)
                output_window   = JSON.parse(response.output_window)
                loss            = JSON.parse(response.loss)

                console.log("price: ", symbol, current_price, predicted_price, model_name, input_window, output_window, loss)

                document.getElementById('stock-symbol').textContent  = symbol[0]
                document.getElementById('stock-price').textContent   = current_price
                document.getElementById('stock-pred').textContent    = predicted_price[0]
                document.getElementById('m-name').textContent        = model_name[0]
                document.getElementById('m-iwin').textContent        = input_window
                document.getElementById('m-owin').textContent        = output_window
                document.getElementById('m-loss').textContent        = loss
            }
        })
    })

    $('.model-select').on('click', function() {
        side = document.getElementById('side-dropbtn').textContent;
        qty = document.getElementById('stock-qty').value;
        symbol = document.getElementById('stock-symbol').textContent;
        current_price = document.getElementById('stock-price').textContent;
        pred_price = document.getElementById('stock-pred').textContent;
        model_name = document.getElementById('m-name').textContent;

        var formData = new FormData();
        formData.append('side', side);
        formData.append('qty', qty);
        formData.append('symbol', symbol);
        formData.append('current_price', current_price);
        formData.append('pred_price', pred_price);
        formData.append('model_name', model_name);
        $.ajax({
            url: '/trading/stocks/trade',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){

            }
        })
    })

    $('.s3m-downloader').on('click', function() {
        all_checks = document.querySelectorAll('.s3m-select');

        var m_names = [];
        all_checks.forEach(check => {
            if (check.checked) {
                m_names.push(document.querySelector(`label[for="${check.id}"]`).textContent)
            }
        });

        var formData = new FormData();
        formData.append('m_names', m_names);

        $.ajax({
            url: '/trading/stocks/s3modeldownload',
            type: 'POST',
            data: formData,
            processData: false,
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            contentType: false,
            success: function(response){
                alert("Download is successful!")
            }
        })
    })
});