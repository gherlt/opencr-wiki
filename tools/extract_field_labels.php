<?php

/**
 * The names of the fields as the pop-ups show them, in the five interface languages.
 *
 *     php tools/extract_field_labels.php APP_DIR > data/field_labels.tsv
 *     php tools/extract_field_labels.php APP_DIR texts > data/interface_texts.tsv
 *
 * APP_DIR is a checkout of the (private) application repository. The application keeps one list of
 * field names for its change log; every name is a key of its language files. The second form writes
 * every text of the interface (key and the five languages), for the headings of the sections and for
 * checking the labels quoted in the guides. Nothing is run but the language files; no database.
 */
if ($argc < 2) {
    fwrite(STDERR, "usage: php extract_field_labels.php APP_DIR [texts]\n");
    exit(1);
}
$app = rtrim($argv[1], '/\\');
const LANGS = ['eng', 'deu', 'spa', 'fra', 'ita'];

function flat(array $texts, string $prefix, array &$out): void
{
    foreach ($texts as $key => $value) {
        is_array($value) ? flat($value, "$prefix.$key", $out) : $out["$prefix.$key"] = (string) $value;
    }
}

$texts = [];
foreach (LANGS as $lang) {
    foreach (glob("$app/resources/lang/$lang/*.php") as $file) {
        $group = basename($file, '.php');
        if ($group === 'unused') {
            continue;
        }
        $content = include $file;
        $flat = [];
        is_array($content) && flat($content, $group, $flat);
        foreach ($flat as $key => $value) {
            $texts[$key][$lang] = str_replace(["\t", "\r", "\n"], [' ', '', '\\n'], $value);
        }
    }
}

if (($argv[2] ?? '') === 'texts') {
    ksort($texts);
    echo "key\t", implode("\t", LANGS), "\n";
    foreach ($texts as $key => $row) {
        echo $key;
        foreach (LANGS as $lang) {
            echo "\t", $row[$lang] ?? '';
        }
        echo "\n";
    }
    exit;
}

$name = function (string $key, array $values, string $lang) use ($texts): string {
    $text = $texts[$key][$lang] ?? $texts[$key]['eng'] ?? $key;
    foreach ($values as $name => $value) {
        $text = str_replace(":$name", (string) $value, $text);
    }

    return rtrim(strip_tags($text), ': ');
};

// code of a kind of row -> its table, from the change log's list of models
$tables = [];
preg_match_all("/'(\w+)'\s*=>\s*Models\\\\(\w+)::class/", file_get_contents("$app/app/Services/ChangeLog/Tables.php"), $found, PREG_SET_ORDER);
foreach ($found as [, $code, $model]) {
    $source = file_get_contents("$app/app/Models/$model.php");
    if (preg_match('/\$table\s*=\s*[\'"](\w+)[\'"]/', $source, $m)) {
        $tables[$code] = $m[1];
    }
}

require "$app/app/Services/ChangeLog/FieldLabels.php";
echo "table\tcolumn\t", implode("\t", LANGS), "\n";
foreach (App\Services\ChangeLog\FieldLabels::all() as $code => $fields) {
    if (! isset($tables[$code])) {
        continue;
    }
    foreach ($fields as $column => $label) {
        echo $tables[$code], "\t", $column;
        foreach (LANGS as $lang) {
            $parts = [];
            foreach ((array) $label as $key => $value) {
                $parts[] = is_string($key) ? $name($key, $value, $lang) : $name($value, [], $lang);
            }
            echo "\t", implode(': ', $parts);
        }
        echo "\n";
    }
}
