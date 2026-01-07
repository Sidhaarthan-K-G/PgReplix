$(document).ready(function () {
     let selectedChoice = 1;

     $('#subscriptionSearch').on('keyup', applySearchFilter);

     const currentPath = window.location.pathname;
     $('.nav-link').each(function () {
          const link = $(this).attr('href');
          if (link === currentPath) {
               $(this).addClass('link-active');
          }
     });

     $('#serverDropdown').select2({
          placeholder: 'Select the servers',
          allowClear: true,
          templateResult: formatServer,
          templateSelection: formatServer,
          ajax: {
               url: '/api/get_servers',
               dataType: 'json',
               processResults: function (data) {
                    return {
                         results: data.map(server => ({
                              id: server.server_id,
                              text: `${server.server_name} - ${server.server_ip}`
                         }))
                    };
               }
          }
     });

     $('#refreshTableBtn').on('click', function () {
          const selectedServer = $('#serverDropdown').select2('data')[0];
          if (!selectedServer || !selectedServer.text) return;
          const serverIP = selectedServer.text.split(' - ')[1];
          if (!serverIP) return;
          fetchData(selectedChoice, serverIP, applySearchFilter);
     });

     $('#serverDropdown').on('select2:select', function (e) {
          const selectedServer = e.params.data;
          const serverIP = selectedServer.text.split(' - ')[1];
          if (!serverIP) {
               alert("Server IP could not be extracted.");
               return;
          }
          showSpinner();
          setTimeout(() => {
               fetchData(selectedChoice, serverIP, applySearchFilter);
          }, 10);
     });

     $('#tabMenu button').on('click', function () {
          $('#tabMenu button').removeClass('active').attr('aria-selected', 'false');
          $(this).addClass('active').attr('aria-selected', 'true');
          selectedChoice = $(this).data('choice');
          const selectedServer = $('#serverDropdown').select2('data')[0];
          if (!selectedServer || !selectedServer.text) return;
          const serverIP = selectedServer.text.split(' - ')[1];
          if (!serverIP) return;
          fetchData(selectedChoice, serverIP, applySearchFilter);
     });
});

function formatServer(server) {
     if (!server.id) {
          return $('<span><i class="fa-solid fa-server me-2"></i> Select the servers</span>');
     }
     return $('<span><i class="fa-solid fa-server me-2"></i> ' + server.text + '</span>');
}

function showSpinner() {
     $('#subscriptionTable tbody').html(`
          <tr>
               <td colspan="8" class="text-center py-4">
                    <div class="spinner-border text-light" role="status">
                         <span class="visually-hidden">Loading...</span>
                    </div>
                    <div class="mt-2">Loading data...</div>
               </td>
          </tr>
     `);
}

function setTableHeaders(choice) {
     const thead = $('#subscriptionTable thead');
     thead.empty();
     if (choice == 1) {
          thead.append(`
               <tr>
                    <th>Sub ID</th>
                    <th>Subscription Name</th>
                    <th>PID</th>
                    <th>Received LSN</th>
                    <th>Last Msg Send Time</th>
                    <th>Last Msg Receipt Time</th>
                    <th>Latest End LSN</th>
                    <th>Latest End Time</th>
               </tr>`);
     } else {
          thead.append(`
               <tr>
                    <th>Sub ID</th>
                    <th>Subscription Name</th>
                    <th>Sub DB ID</th>
                    <th>Sub Conn Info</th>
                    <th>Sub Enabled</th>
               </tr>`);
     }
}

function updateTable(subscriptions, choice) {
     const tbody = $('#subscriptionTable tbody');
     tbody.empty();
     if (!subscriptions || subscriptions.length === 0) {
          const colspan = choice == 1 ? 8 : 5;
          tbody.append(`<tr><td colspan="${colspan}" class="text-center violet-text">No subscriptions found.</td></tr>`);
          return;
     }
     subscriptions.forEach(sub => {
          if (choice == 1) {
               tbody.append(`
                    <tr>
                         <td>${sub.subid || ''}</td>
                         <td>${sub.subname || ''}</td>
                         <td>${sub.pid || ''}</td>
                         <td>${sub.received_lsn || ''}</td>
                         <td>${sub.last_msg_send_time || ''}</td>
                         <td>${sub.last_msg_receipt_time || ''}</td>
                         <td>${sub.latest_end_lsn || ''}</td>
                         <td>${sub.latest_end_time || ''}</td>
                    </tr>`);
          } else {
               tbody.append(`
                    <tr>
                         <td>${sub.subid || ''}</td>
                         <td>${sub.subname || ''}</td>
                         <td>${sub.subdbid || ''}</td>
                         <td>${sub.subconninfo || ''}</td>
                         <td>${sub.subenabled === 't' ? 'Yes' : 'No'}</td>
                    </tr>`);
          }
     });
}

function fetchData(choice, serverIP, callback = null) {
     showSpinner();
     setTableHeaders(choice);

     setTimeout(() => {
          $.ajax({
               url: '/api/get_slot_data',
               method: 'POST',
               contentType: 'application/json',
               data: JSON.stringify({ server_ip: serverIP, choice: choice }),
               success: function (response) {
                    $('#subscriptionTableContainer').show();
                    updateTable(response.data, choice);
                    if (typeof callback === 'function') {
                         callback();
                    }
               },
               error: function (err) {
                    console.error('❌ AJAX error:', err);
                    $('#subscriptionTable tbody').html(`<tr><td colspan="8" class="text-center violet-text">Failed to load data.</td></tr>`);
               }
          });
     }, 500);
}

function applySearchFilter() {
     const searchText = $('#subscriptionSearch').val().toLowerCase();
     $('#subscriptionTable tbody tr').each(function () {
          const subscriptionName = $(this).find('td:nth-child(2)').text().toLowerCase();
          $(this).toggle(subscriptionName.includes(searchText));
     });
}
