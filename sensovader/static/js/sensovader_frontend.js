function softicEmailValido (email) {
	return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
	}

function softicNifValido(nif) {
	return softicValidarCif(nif) || softicValidarDni(nif);
	}

function softicValidarCif(value) {
    
    // Texto común en todos los formatos
    if (!value.match('((^[A-Z]{1}[0-9]{7}[A-Z0-9]{1}$|^[T]{1}[A-Z0-9]{8}$)|^[0-9]{8}[A-Z]{1}$)')) {
        return false;
    }

    /* Inicio validacion NIF */
    if (/^[0-9]{8}[A-Z]{1}$/.test(value)) {
        return ("TRWAGMYFPDXBNJZSQVHLCKE".charAt(value.substring(8, 0) % 23) === value.charAt(8));
    }
    //  Hay ciertos NIFs que empiezan por K, L o M
    if (/^[KLM]{1}/.test(value)) {
        return (value[ 8 ] === String.fromCharCode(64));
    }
    /* Fin validacion NIF */

    
    /* Inicio validacion NIE */
    if (/^[T]{1}/.test(value)) {
        return (value[ 8 ] === /^[T]{1}[A-Z0-9]{8}$/.test(value));
    }

    // Con los que empiezan por XYZ
    if (/^[XYZ]{1}/.test(value)) {
        return (
                value[ 8 ] === "TRWAGMYFPDXBNJZSQVHLCKE".charAt(
                value.replace('X', '0')
                .replace('Y', '1')
                .replace('Z', '2')
                .substring(0, 8) % 23
                )
                );
    }
    /* Fin validacion NIE */

    /* Inicio validacion CIF */
    var sum,
        num = [],
        digitoControl;


    for (var i = 0; i < 9; i++) {
        num[ i ] = parseInt(value.charAt(i), 10);
    }

    // Comprobamos el CIF
    sum = num[ 2 ] + num[ 4 ] + num[ 6 ];
    for (var count = 1; count < 8; count += 2) {
        var tmp = (2 * num[ count ]).toString(),
                tmpValor = tmp.charAt(1);

        sum += parseInt(tmp.charAt(0), 10) + (tmpValor === '' ? 0 : parseInt(tmpValor, 10));
    }

    if (/^[ABCDEFGHJNPQRSUVW]{1}/.test(value)) {
        sum += '';
        digitoControl = 10 - parseInt(sum.charAt(sum.length - 1), 10);
        value += digitoControl;
        return (num[ 8 ].toString() === String.fromCharCode(64 + digitoControl) || num[ 8 ].toString() === value.charAt(value.length - 1));
    }
    /* Fin validacion CIF */

    return false;

}

 

/*

 * Tiene que recibir el dni sin espacios ni guiones

 * Esta funcion es llamada

 */

function softicValidarDni(dni)

{

	var lockup = 'TRWAGMYFPDXBNJZSQVHLCKE';

	var valueDni=dni.substr(0,dni.length-1);

	var letra=dni.substr(dni.length-1,1).toUpperCase();

 

	if(lockup.charAt(valueDni % 23)==letra)

		return true;

	return false;

}

function softicVerDialogo(titulo,contenido,ancho,alto) {
	if (ancho) $("#capaDialogo").width(ancho);
	if (alto) $("#capaDialogo").height(alto);
	$("#capaFondo").css("display","block");
	$("#capaDialogoTitulo").html(titulo);
	$("#capaDialogoContenido").html(contenido);
	$("#capaDialogoContenido").scrollTop(0);
	softicDelegarEventos();
	$("#capaContenedorDialogo").addClass("visible");
	$("#capaDialogoIconoCerrar").unbind("click").bind("click",function(e) {
		e.stopPropagation();
		e.preventDefault();
		softicOcultarDialogo();
		});
	}

function softicOcultarDialogo() {
	$("#capaContenedorDialogo").removeClass("visible");
	$("#capaFondo").css("display","none");
	}

function softicCheckbox(e) {
	if ($(this).hasClass("checkbox")) {
		tImagen=$(this).prop("checked") ? "/trosma/static/img/logoCheckboxOn.jpeg" : "/trosma/static/img/logoCheckboxOff.jpeg";
		$("label[for='"+$(this).attr("id")+"']").find("span").addClass("contenedorImagen");
		$("label[for='"+$(this).attr("id")+"']").find("span").html("<img style='max-width:24px;max-height:24px' src='"+tImagen+"'>");
		}
	}
function softicDelegarEventos() {
	$(".checkbox").bind("change",softicCheckbox);
	$(".checkbox").each(function(e) {
		if ($(this).hasClass("checkbox")) {
			tImagen=$(this).prop("checked") ? "/trosma/static/img/logoCheckboxOn.jpeg" : "/trosma/static/img/logoCheckboxOff.jpeg";
			$("label[for='"+$(this).attr("id")+"']").find("span").addClass("contenedorImagen");
			$("label[for='"+$(this).attr("id")+"']").find("span").html("<img style='max-width:24px;max-height:24px' src='"+tImagen+"'>");
			}
		});
	}
function softicValidarCuentaBanco(cuenta) {
	return softicValidarIban(cuenta) || softicValidarCCC(cuenta);	
	}
function softicValidarIban(IBAN) {
    IBAN = IBAN.toUpperCase();
    IBAN = IBAN.trim();
    IBAN = IBAN.replace(/\s/g, "");
    var letra1,letra2,num1,num2;
    var isbanaux;
    var numeroSustitucion;
    if (IBAN.length != 24) { return false; }
    letra1 = IBAN.substring(0, 1);
    letra2 = IBAN.substring(1, 2);
    num1 = getnumIBAN(letra1);
    num2 = getnumIBAN(letra2);
    isbanaux = String(num1) + String(num2) + IBAN.substring(2);
    isbanaux = isbanaux.substring(6) + isbanaux.substring(0,6);
    resto = modulo97(isbanaux);
    if (resto == 1){ return true; }
    else{return false; }
	}

function modulo97(iban) {
    var parts = Math.ceil(iban.length/7);
    var remainer = "";
    for (var i = 1; i <= parts; i++) remainer = String(parseFloat(remainer+iban.substr((i-1)*7, 7))%97);
    return remainer;
	}

function getnumIBAN(letra) {
    ls_letras = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    return ls_letras.search(letra) + 10;
	}

function softicValidarCCC(val){
	tRes=false;
    var banco = val.substring(0,4);
    var sucursal = val.substring(4,8);
    var dc = val.substring(8,10);
    var cuenta=val.substring(10,20);
    var CCC = banco+sucursal+dc+cuenta;
    if (!/^[0-9]{20}$/.test(banco+sucursal+dc+cuenta)) { tRes=false; }
    else {
        valores = new Array(1, 2, 4, 8, 5, 10, 9, 7, 3, 6);
        control = 0;
        for (i=0; i<=9; i++) control += parseInt(cuenta.charAt(i)) * valores[i];
        control = 11 - (control % 11);
        if (control == 11) control = 0;
        else if (control == 10) control = 1;
        if(control!=parseInt(dc.charAt(1))) { tRes=false; }
        else { tRes=true; }
        if (tRes) {
        	control=0;
        	var zbs="00"+banco+sucursal;
        	for (i=0; i<=9; i++) control += parseInt(zbs.charAt(i)) * valores[i];
        	control = 11 - (control % 11);
        	if (control == 11) { control = 0; }
        	else if (control == 10) { control = 1; }
        	if(control!=parseInt(dc.charAt(0))) { tRes=false; }        
        	else { tRes=true; }
        	}
    	}
    return tRes;
	}
function softicValidarSS(nass) { 
	tRes=false;
	var d=0,a1;
	var resto=0; var rest =0;
	var a = nass.substring(0,2);
	var b = nass.substring(2,10);
	var c = nass.substring(10,12);
	var e = nass.substring(2,10);
	var incr = 2;
	var digito = nass.substr(incr,incr-1);
	if( b < 10000000 ) {
		d = b+ a*10000000;
		resto = d % 97 ;
		if(resto==c) { tRes=true; }
		else { tRes=false; }
		}
	else {
		while (digito == 0) {
			digito = nass.substr(incr+1,1);
			e = nass.substring(incr+1,nass.length-incr-3);
			incr++;
			}
		d = a+ e;
		rest = d % 97;
		if(rest==c) { tRes=true; }
		else{ tRes=false; }
		}
	return tRes;
	}
function numeroPositivo(numero) {
	console.log(numero+" - "+typeof numero);
	return (typeof numero==='number') && (numero>=0) ? true : false;
	}