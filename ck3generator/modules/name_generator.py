import math
import random
import re
from typing import Any, Dict, List, Optional, Tuple

VOWELS = "aeiouyɑ'əøɛœæɶɒɨɪɔɐʊɤɯаоиеёэыуюяàèìòùỳẁȁȅȉȍȕáéíóúýẃőűâêîôûŷŵäëïöüÿẅãẽĩõũỹąęįǫųāēīōūȳăĕĭŏŭǎěǐǒǔȧėȯẏẇạẹịọụỵẉḛḭ"


def vowel(char: str) -> bool:
    if char is None:
        return False
    else:
        return char in VOWELS


class NameGenerator:
    def __init__(
        self,
        use_prob: bool,
        bigram: int,
        namebases: List[Dict[str, Any]],
        *args,
        **kwargs,
    ) -> None:
        self.use_prob = use_prob
        self.use_bigram = True if bigram > 0 else False
        self.bigram = bigram
        self.namebases = namebases
        self.chains = dict()

    def fit(self) -> None:
        for name, namebase in self.namebases.items():
            if self.use_bigram:
                syllables, syllable_weights = self._process_string_bigram(
                    namebase["base"]
                )
            else:
                syllables, syllable_weights = self._process_string(namebase["base"])
            self.chains[name] = syllables, syllable_weights

    def generate(
        self, base: str, min_len: Optional[int] = None, max_len: Optional[int] = None
    ):
        if min_len is None:
            min_len = self.namebases[base]["min"]
        if max_len is None:
            max_len = self.namebases[base]["max"]
        chain, probs = self.chains[base]
        basic_name = self._generate_basic(chain, probs, min_len, max_len)
        return self._postprocess_name(basic_name, self.namebases[base]["dbl"])

    def _generate_basic(
        self, chain: List[str], probs: List[float], min_len: int, max_len: int
    ) -> str:
        v = chain[""]
        weights = probs[""]
        cur = random.choices(v, weights=weights)[0]
        w = ""
        for i in range(20):
            if cur == "":
                if len(w) < min_len:
                    cur = ""
                    w = ""
                    v = chain[""]
                    weights = probs[""]
                else:
                    break
            else:
                if (len(w) + len(cur)) > max_len:
                    if len(w) < min_len:
                        w += cur
                    break
                else:
                    if cur[-1] is not None:
                        v = chain[cur[-1]]
                        weights = probs[cur[-1]]
                    else:
                        v = chain[""]
                        weights = probs[""]

            w += cur
            cur = random.choices(v, weights=weights)[0]
        return w

    def _postprocess_name(self, name: str, dbl: str) -> str:
        if name[-1] == "'" or name[-1] == " " or name[-1] == "-":
            name = name[:-1]
        process_name = ""
        for i in range(len(name)):
            c = name[i]
            if i + 1 < len(name) and c == name[i + 1] and c not in dbl:
                continue
            if len(process_name) == 0:
                process_name += c.upper()
                continue
            if process_name[-1] == "-" and c == " ":
                continue
            if process_name[-1] == " ":
                process_name += c.upper()
                continue
            if process_name[-1] == "-":
                process_name += c.upper()
                continue
            process_name += c
        return process_name

    def _process_string(self, string: str) -> Tuple[Dict[str, str], Dict[str, float]]:
        chain = dict()
        array = string.split(",")
        for n in array:
            name = n.strip().lower()
            basic = not bool(re.search(r"[^\x00-\x7F]", name))
            i = -1
            while i < len(name):
                syllable = ""
                prev = name[i] if i >= 0 else ""
                v = 0
                c = i + 1
                while c < len(name) and len(syllable) < 5:
                    that = name[c]
                    next_char = name[c + 1] if c + 1 < len(name) else None  # next char
                    syllable += that
                    if syllable == " " or syllable == "-":
                        break  # syllable starts with space or hyphen
                    if not next_char or next_char == " " or next_char == "-":
                        break  # no need to check
                    if vowel(that):
                        v = 1  # check if letter is vowel
                    if that == "y" and next_char == "e":
                        c += 1
                        continue  # 'ye'
                    if basic:
                        if that == "o" and next_char == "o":
                            c += 1
                            continue  # 'oo'
                        if that == "e" and next_char == "e":
                            c += 1
                            continue  # 'ee'
                        if that == "a" and next_char == "e":
                            c += 1
                            continue  # 'ae'
                        if that == "c" and next_char == "h":
                            c += 1
                            continue  # 'ch'
                    if vowel(that) and that == next_char:
                        break
                    if v and vowel(name[c + 2] if c + 2 < len(name) else None):
                        break
                    c += 1
                if prev not in chain:
                    chain[prev] = {}
                chain[prev][syllable] = chain[prev].get(syllable, 0) + 1
                i += len(syllable) if syllable else 1
        syllables, syllable_weights = dict(), dict()
        for k, v in chain.items():
            syllables[k] = []
            syllable_weights[k] = []
            for syl, wght in v.items():
                syllables[k].append(syl)
                syllable_weights[k].append(wght)
        for k, v in syllable_weights.items():
            syllable_weights[k] = [math.log2(x) + 1 for x in syllable_weights[k]]
        return syllables, syllable_weights

    def _process_string_bigram(
        self, string: str
    ) -> Tuple[Dict[str, str], Dict[str, float]]:
        chain = dict()
        array = string.split(",")
        bigram_dict = dict()
        for n in array:
            name = n.strip().lower()
            for i in range(len(name) - 2):
                t = name[i : i + 2]
                bigram_dict[t] = bigram_dict.get(t, 0) + 1
        bigrams = sorted(bigram_dict.items(), key=lambda item: item[1], reverse=True)
        bigrams = [bigrams[i][0] for i in range(min(self.bigram, len(bigrams)))]
        for n in array:
            name = n.strip().lower()
            basic = not bool(re.search(r"[^\x00-\x7F]", name))
            i = -1
            while i < len(name):
                syllable = ""
                prev = name[i] if i >= 0 else ""
                v = 0
                c = i + 1
                while c < len(name) and len(syllable) < 5:
                    that = name[c]
                    next_char = name[c + 1] if c + 1 < len(name) else None  # next char
                    syllable += that
                    if syllable == " " or syllable == "-":
                        break  # syllable starts with space or hyphen
                    if not next_char or next_char == " " or next_char == "-":
                        break  # no need to check
                    if vowel(that):
                        v = 1  # check if letter is vowel
                    if that == "y" and next_char == "e":
                        c += 1
                        continue  # 'ye'
                    if basic:
                        if that == "o" and next_char == "o":
                            c += 1
                            continue  # 'oo'
                        if that == "e" and next_char == "e":
                            c += 1
                            continue  # 'ee'
                        if that == "a" and next_char == "e":
                            c += 1
                            continue  # 'ae'
                        if that == "c" and next_char == "h":
                            c += 1
                            continue  # 'ch'
                    flag = 0
                    for bi in bigrams:
                        if that == bi[0] and next_char == bi[1]:
                            flag = 1
                            break
                    if flag:
                        c += 1
                        continue
                    if vowel(that) and that == next_char:
                        break
                    if v and vowel(name[c + 2] if c + 2 < len(name) else None):
                        break
                    c += 1
                if prev not in chain:
                    chain[prev] = {}
                chain[prev][syllable] = chain[prev].get(syllable, 0) + 1
                i += len(syllable) if syllable else 1
        syllables, syllable_weights = dict(), dict()
        for k, v in chain.items():
            syllables[k] = []
            syllable_weights[k] = []
            for syl, wght in v.items():
                syllables[k].append(syl)
                syllable_weights[k].append(wght)
        for k, v in syllable_weights.items():
            syllable_weights[k] = [math.log2(x) + 1 for x in syllable_weights[k]]
        return syllables, syllable_weights
