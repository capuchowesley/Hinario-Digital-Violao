# Métodos expostos ao JavaScript precisam manter o nome
-keepclassmembers class br.com.hinario.violao.MainActivity$Bridge {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes JavascriptInterface
