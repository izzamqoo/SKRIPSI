<?php 

$stok = 3;

if ($stok == 16){
    echo "stok barang";
} elseif ($stok < 5) {
    echo "stok hampir habis"; 
} elseif ($stok > 10){
    echo "stok ada";
}else {
    echo "stok aman";
}
?>