// // Copyright (c) 2025, Oumar and contributors
// // For license information, please see license.txt

// frappe.ui.form.on("Update Geoserver Property", {
//     refresh: function(frm) {
//         // Listen for progress updates
//         setup_progress_listener(frm);
//     },
    
//     onload: function(frm) {
//         // Also setup listener on load
//         setup_progress_listener(frm);
//     }
// });

// function setup_progress_listener(frm) {
//     // Remove any existing listener to avoid duplicates
//     frappe.realtime.off('geoserver_update_progress');
    
//     // Listen for geoserver update progress events
//     frappe.realtime.on('geoserver_update_progress', function(data) {
//         // Only process if this is for the current document
//         if (data.doc_name !== frm.doc.name) {
//             return;
//         }
        
//         if (data.status === 'started') {
//             // Show initial progress bar
//             frappe.show_progress(
//                 __('Updating GeoServer Properties...'), 
//                 0, 
//                 100, 
//                 __('Starting update process...')
//             );
            
//             frappe.show_alert({
//                 message: __('GeoServer update started. Total records: {0}', [data.total_records]),
//                 indicator: 'blue'
//             });
            
//         } else if (data.status === 'processing') {
//             // Update progress bar
//             const progressPercent = data.progress_percentage || 0;
//             const message = __('{0} of {1} batches completed', [data.batch, data.total_batches]);
            
//             frappe.show_progress(
//                 __('Updating GeoServer Properties...'), 
//                 progressPercent, 
//                 100, 
//                 message
//             );
            
//             // Optional: Show which category is being processed
//             if (data.category_label) {
//                 const categoryDisplay = data.category_label === 'visited' ? 'Visited' : 'To Visit';
//                 console.log(`Processing ${categoryDisplay} records - Batch ${data.batch}/${data.total_batches}`);
//             }
            
//         } else if (data.status === 'completed') {
//             // Hide progress bar and show completion message
//             frappe.hide_progress();
            
//             frappe.show_alert({
//                 message: __('GeoServer update completed successfully!'),
//                 indicator: 'green'
//             }, 5);
            
//             // Optionally reload the form to show updated comments
//             frm.reload_doc();
            
//         } else if (data.status === 'error') {
//             // Hide progress bar and show error
//             frappe.hide_progress();
            
//             frappe.show_alert({
//                 message: __('Error in batch {0}: {1}', [data.batch, data.error]),
//                 indicator: 'red'
//             }, 10);
            
//             frappe.msgprint({
//                 title: __('Update Error'),
//                 message: __('An error occurred during the update process. Check Error Log for details.'),
//                 indicator: 'red'
//             });
//         }
//     });
// }

// // Optional: Clean up listener when leaving the form
// frappe.ui.form.on("Update Geoserver Property", {
//     onload_post_render: function(frm) {
//         // Ensure listener is active
//         setup_progress_listener(frm);
//     },
    
//     before_save: function(frm) {
//         // You can add validation or warnings here if needed
//     }
// });