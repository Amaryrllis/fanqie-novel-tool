import unittest

from noveltool.sources.fanqie import parse_rank_html


class FanqieParserTest(unittest.TestCase):
    def test_parse_embedded_rank_json(self):
        html = '''
        <script>
        window.__INITIAL_STATE__={"rank":{"serverRendered":true,"book_list":[
          {"bookName":"书A","author":"作者A","abstract":"都市怪谈+规则能力","creationStatus":"1","read_count":"120000","currentPos":1,"bookId":"1001","lastChapterUpdateTime":"1710000000"},
          {"bookName":"书B","author":"作者B","abstract":"权谋+成长","creationStatus":"0","read_count":"80000","currentPos":2,"bookId":"1002"}
        ]}};
        </script>
        '''
        books = parse_rank_html(html, top_n=2, source_url="https://fanqienovel.com/rank")
        self.assertEqual(len(books), 2)
        self.assertEqual(books[0].title, "书A")
        self.assertEqual(books[0].status, "连载中")
        self.assertEqual(books[0].readers, "在读:12万")
        self.assertEqual(books[0].source_url, "https://fanqienovel.com/page/1001")

    def test_parse_basic_rank_html(self):
        html = """
        <html><body>
        <p>统计时间截止至 05-23 24:00</p>
        <h2># 01</h2>
        <span>-</span><img alt="Image: 书A" />
        <a>书A</a><a>作者A</a>
        <p>都市怪谈+规则能力。主角接到异常工单。</p>
        <p>连载中</p><p>在读：10万</p>
        <h2># 02</h2>
        <span>1</span><img alt="Image: 书B" />
        <a>书B</a><a>作者B</a>
        <p>权谋+成长。主角在压力下反击。</p>
        <p>已完结</p><p>在读：8万</p>
        </body></html>
        """
        books = parse_rank_html(html, top_n=2, source_url="https://example.test/rank")
        self.assertEqual(len(books), 2)
        self.assertEqual(books[0].rank, 1)
        self.assertEqual(books[0].title, "书A")
        self.assertEqual(books[0].author, "作者A")
        self.assertEqual(books[0].status, "连载中")
        self.assertEqual(books[0].readers, "在读:10万")
        self.assertIn("规则能力", books[0].summary)


if __name__ == "__main__":
    unittest.main()
