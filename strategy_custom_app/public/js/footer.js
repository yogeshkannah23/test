const $footer = $('footer'); 

function footerText(){
    if ($footer.length) {
        $footer
            .addClass('custom-footer') // Add a class if not already present
            .css({
                display: 'flex',
                gap: '40px',
                justifyContent: 'center',
                textAlign: 'center',
                padding: '10px',
                bottom: '0px',
                width: '100%'
            })
            .html(`                
                <img src="/files/logo-dgi (1).png" alt="Image 1" width="50" height="50"/>
                <img src="/files/logo-2.png" alt="Image 2" width="50" height="50"/>
                <img src="/files/logo-2-1.png" alt="Image 3" width="80" height="50"/>
            `);
    } else {
        console.warn('Footer tag not found on the page.');
    }
}

footerText()
